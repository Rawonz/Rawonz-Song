"""Yerelde çalıştırmak için: python server.py"""
import os

import uvicorn

from api.index import app

if __name__ == "__main__":
    host = os.environ.get("SB_HOST", "127.0.0.1")
    port = int(os.environ.get("SB_PORT", "8787"))
    uvicorn.run(app, host=host, port=port)
