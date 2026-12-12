"""Voz da Freya: reconhecimento e síntese por provedores compatíveis.

Sem provedor configurado, a conversa continua por texto.
Chaves ficam em variáveis de ambiente, nunca no cofre.
"""

from __future__ import annotations

import json
import os
import urllib.request
import uuid
from typing import Any


def transcribe_audio(audio: bytes, profile: dict[str, Any]) -> str:
    base_url = (
        profile.get("voice_base_url")
        or os.environ.get("FREYA_VOICE_BASE_URL", "")
    ).rstrip("/")
    model = profile.get("stt_model") or os.environ.get("FREYA_STT_MODEL", "whisper-1")
    if not base_url or not audio:
        return ""
    boundary = uuid.uuid4().hex
    body = b""
    body += f"--{boundary}\r\n".encode()
    body += b'Content-Disposition: form-data; name="file"; filename="audio.ogg"\r\n'
    body += b"Content-Type: audio/ogg\r\n\r\n" + audio + b"\r\n"
    body += f"--{boundary}\r\n".encode()
    body += b'Content-Disposition: form-data; name="model"\r\n\r\n'
    body += model.encode() + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    request = urllib.request.Request(
        f"{base_url}/audio/transcriptions",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    api_key = os.environ.get("FREYA_VOICE_API_KEY", "")
    if api_key:
        request.add_header("Authorization", f"Bearer {api_key}")
    with urllib.request.urlopen(request, timeout=120) as response:
        data = json.loads(response.read().decode("utf-8"))
    return str(data.get("text", "")).strip()


def synthesize_speech(text: str, profile: dict[str, Any]) -> bytes:
    base_url = (
        profile.get("voice_base_url")
        or os.environ.get("FREYA_VOICE_BASE_URL", "")
    ).rstrip("/")
    model = profile.get("tts_model") or os.environ.get("FREYA_TTS_MODEL", "tts-1")
    voice = profile.get("voice_name") or "alloy"
    if not base_url:
        return b""
    payload = json.dumps(
        {"model": model, "voice": voice, "input": text[:4000]}
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url}/audio/speech",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    api_key = os.environ.get("FREYA_VOICE_API_KEY", "")
    if api_key:
        request.add_header("Authorization", f"Bearer {api_key}")
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()
