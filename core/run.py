"""Inicia a Freya localmente: python core/run.py"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import uvicorn

if __name__ == "__main__":
    host = os.environ.get("FREYA_HOST", "127.0.0.1")
    port = int(os.environ.get("FREYA_PORT", "8765"))
    print(f"Freya rodando em http://{host}:{port}")
    uvicorn.run("freya.app:app", host=host, port=port)
