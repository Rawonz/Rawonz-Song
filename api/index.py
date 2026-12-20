"""Şarkı Bulucu tanıma sunucusu (yerelde ve Vercel'de çalışır).

Eklentiden gelen ses kaydını (WAV) alır, shazamio ile tanır ve sade bir JSON döner.
Varsayılan olarak sadece bu bilgisayardan erişilebilir (127.0.0.1).
"""
import os
import urllib.parse

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from shazamio import Shazam

API_KEY = os.environ.get("SB_API_KEY", "")  # boşsa anahtar istenmez
MAX_BYTES = 8 * 1024 * 1024

app = FastAPI(title="Şarkı Bulucu Sunucusu")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

shazam = Shazam(language="tr-TR", endpoint_country="TR")


def _find_section(track: dict, kind: str):
    for s in track.get("sections", []) or []:
        if s.get("type") == kind:
            return s
    return None


def _album(track: dict) -> str:
    song = _find_section(track, "SONG") or {}
    for m in song.get("metadata", []) or []:
        if m.get("title") == "Album":
            return m.get("text", "")
    return ""


def _apple_music_id(track: dict) -> str:
    hub = track.get("hub") or {}
    for a in hub.get("actions", []) or []:
        if a.get("type") == "applemusicplay" and a.get("id"):
            return str(a["id"])
    for opt in hub.get("options", []) or []:
        for a in opt.get("actions", []) or []:
            if a.get("type") == "applemusicplay" and a.get("id"):
                return str(a["id"])
    return ""


def _spotify_search(track: dict) -> str:
    for p in (track.get("hub") or {}).get("providers", []) or []:
        if p.get("type", "").upper() == "SPOTIFY":
            for a in p.get("actions", []) or []:
                uri = a.get("uri", "")
                if uri.startswith("spotify:search:"):
                    q = uri[len("spotify:search:"):]
                    return "https://open.spotify.com/search/" + q
    return ""


async def _youtube_url(track: dict) -> str:
    video = _find_section(track, "VIDEO") or {}
    link = video.get("youtubeurl")
    if not link:
        return ""
    try:
        data = await shazam.get_youtube_data(link)
        for a in data.get("actions", []) or []:
            if a.get("uri", "").startswith("http"):
                return a["uri"]
        return data.get("uri", "") if str(data.get("uri", "")).startswith("http") else ""
    except Exception:
        return ""


@app.get("/health")
async def health():
    return {"ok": True}


@app.post("/recognize")
async def recognize(file: UploadFile = File(...), x_api_key: str = Header(default="")):
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Geçersiz API anahtarı")

    data = await file.read()
    if not data or len(data) > MAX_BYTES:
        raise HTTPException(status_code=400, detail="Ses dosyası boş veya çok büyük")

    try:
        out = await shazam.recognize(data)
    except Exception as e:  # ağ hatası, Shazam tarafı vb.
        raise HTTPException(status_code=502, detail=f"Tanıma başarısız: {e}")

    track = out.get("track")
    if not track:
        return {"found": False}

    title = track.get("title", "")
    artist = track.get("subtitle", "")
    images = track.get("images") or {}
    return {
        "found": True,
        "title": title,
        "artist": artist,
        "album": _album(track),
        "cover": images.get("coverarthq") or images.get("coverart") or "",
        "appleMusicId": _apple_music_id(track),
        "spotifySearch": _spotify_search(track),
        "shazamUrl": track.get("url", ""),
        "youtubeUrl": await _youtube_url(track),
        "query": urllib.parse.quote(f"{artist} {title}"),
    }
