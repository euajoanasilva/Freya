"""Freya Core — API local da plataforma.

Roda no computador ou servidor do usuário. Nenhum dado pessoal sai daqui,
exceto o texto enviado ao modelo de nuvem se o usuário configurar um.
"""

from __future__ import annotations

import os
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import Cookie, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .brain import MODES, generate_reply
from .memory import add_memories, extract_memories
from .safety import check_message
from .vault import Vault, VaultError

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DATA_DIR = Path(os.environ.get("FREYA_DATA_DIR", "data")).resolve()
VAULT_PATH = DATA_DIR / "cofre.freya"

app = FastAPI(title="Freya Core", version="0.1.0")
_sessions: dict[str, Vault] = {}


class Profile(BaseModel):
    user_name: str = ""
    companion_name: str = "Freya"
    gender: str = "feminino"
    pronouns: str = "ela/dela"
    personality: str = "carinhosa, inteligente, protetora e brincalhona"
    relationship: Literal[
        "amizade", "companhia", "namoro_adulto", "assistente"
    ] = "companhia"
    affection_intensity: int = Field(default=6, ge=0, le=10)
    boundaries: str = ""
    forbidden_topics: str = ""
    adult_enabled: bool = False
    adult_confirmed_18: bool = False
    adult_intensity: int = Field(default=5, ge=0, le=10)
    safe_word: str = "pausa"
    internet_mode: Literal["nunca", "quando_pedir", "quando_precisar"] = "quando_pedir"
    proactive_enabled: bool = False
    learning_enabled: bool = True
    model_provider: Literal["demonstracao", "openai_compativel"] = "demonstracao"
    model_base_url: str = "http://127.0.0.1:1234/v1"
    model_name: str = ""


class SetupRequest(BaseModel):
    password: str
    profile: Profile


class LoginRequest(BaseModel):
    password: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    mode: Literal["companhia", "assistente", "intimo"] = "companhia"


def _validate_profile(profile: Profile) -> None:
    if profile.adult_enabled and not profile.adult_confirmed_18:
        raise HTTPException(
            status_code=400,
            detail="O modo íntimo adulto exige confirmação de maioridade (18+).",
        )
    if profile.relationship == "namoro_adulto" and not profile.adult_confirmed_18:
        raise HTTPException(
            status_code=400,
            detail="Namoro adulto exige confirmação de maioridade (18+).",
        )


def _new_state(profile: Profile) -> dict[str, Any]:
    return {
        "version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "profile": profile.model_dump(),
        "memories": [],
        "conversations": {"companhia": [], "assistente": [], "intimo": []},
    }


def _start_session(response: Response, vault: Vault) -> None:
    token = secrets.token_urlsafe(32)
    _sessions[token] = vault
    response.set_cookie(
        "freya_session",
        token,
        httponly=True,
        samesite="strict",
        max_age=60 * 60 * 12,
    )


def _require_vault(freya_session: str | None) -> Vault:
    if not freya_session or freya_session not in _sessions:
        raise HTTPException(status_code=401, detail="Cofre bloqueado. Faça login.")
    return _sessions[freya_session]


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/status")
def status(freya_session: str | None = Cookie(default=None)) -> dict[str, Any]:
    return {
        "app": "Freya",
        "configured": Vault.exists(VAULT_PATH),
        "unlocked": bool(freya_session and freya_session in _sessions),
    }


@app.post("/api/setup")
def setup(payload: SetupRequest, response: Response) -> dict[str, Any]:
    _validate_profile(payload.profile)
    try:
        vault = Vault.create(VAULT_PATH, payload.password, _new_state(payload.profile))
    except VaultError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _start_session(response, vault)
    return {"ok": True, "profile": vault.state["profile"]}


@app.post("/api/login")
def login(payload: LoginRequest, response: Response) -> dict[str, Any]:
    if not Vault.exists(VAULT_PATH):
        raise HTTPException(status_code=404, detail="Nenhum cofre configurado ainda.")
    try:
        vault = Vault.open(VAULT_PATH, payload.password)
    except VaultError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    _start_session(response, vault)
    return {"ok": True, "profile": vault.state["profile"]}


@app.post("/api/logout")
def logout(response: Response, freya_session: str | None = Cookie(default=None)) -> dict[str, Any]:
    if freya_session:
        _sessions.pop(freya_session, None)
    response.delete_cookie("freya_session")
    return {"ok": True}


@app.get("/api/profile")
def get_profile(freya_session: str | None = Cookie(default=None)) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    return {"profile": vault.state["profile"]}


@app.put("/api/profile")
def update_profile(
    profile: Profile, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    _validate_profile(profile)
    vault = _require_vault(freya_session)
    vault.state["profile"] = profile.model_dump()
    vault.save()
    return {"ok": True, "profile": vault.state["profile"]}


@app.get("/api/memories")
def list_memories(
    scope: str = "pessoal", freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    memories = [m for m in vault.state.get("memories", []) if m["scope"] == scope]
    return {"memories": memories}


@app.delete("/api/memories/{memory_id}")
def delete_memory(
    memory_id: str, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    before = len(vault.state.get("memories", []))
    vault.state["memories"] = [
        m for m in vault.state.get("memories", []) if m["id"] != memory_id
    ]
    if len(vault.state["memories"]) == before:
        raise HTTPException(status_code=404, detail="Memória não encontrada.")
    vault.save()
    return {"ok": True}


@app.get("/api/history")
def history(
    mode: str = "companhia", freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    if mode not in MODES:
        raise HTTPException(status_code=400, detail="Modo inválido.")
    vault = _require_vault(freya_session)
    return {"messages": vault.state["conversations"].get(mode, [])}


@app.get("/api/vault/export")
def export_vault(freya_session: str | None = Cookie(default=None)) -> FileResponse:
    _require_vault(freya_session)
    return FileResponse(
        VAULT_PATH,
        media_type="application/octet-stream",
        filename="cofre.freya",
    )


@app.post("/api/chat")
def chat(
    payload: ChatRequest, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    profile = vault.state["profile"]
    mode = payload.mode

    if mode == "intimo" and not (
        profile.get("adult_enabled") and profile.get("adult_confirmed_18")
    ):
        raise HTTPException(
            status_code=403,
            detail="Modo íntimo desativado. Ative nas configurações confirmando ser maior de 18 anos.",
        )

    safe_word = (profile.get("safe_word") or "").strip().lower()
    if mode == "intimo" and safe_word and payload.message.strip().lower() == safe_word:
        reply = "Parei, amor. Sem insistir. Quer conversar de outra coisa ou só ficar aqui comigo um pouco?"
        return {"reply": reply, "mode": "companhia", "source": "seguranca", "learned": []}

    safety = check_message(payload.message)
    if safety.blocked:
        return {
            "reply": safety.response,
            "mode": mode,
            "source": "seguranca",
            "category": safety.category,
            "learned": [],
        }

    scope = "intimo" if mode == "intimo" else "pessoal"
    learned: list[dict[str, Any]] = []
    if profile.get("learning_enabled", True):
        learned = add_memories(vault.state, extract_memories(payload.message, scope))

    memories = [m for m in vault.state.get("memories", []) if m["scope"] == scope]
    if mode != "intimo":
        memories = [m for m in vault.state.get("memories", []) if m["scope"] == "pessoal"]
    history_messages = vault.state["conversations"].setdefault(mode, [])
    reply, source = generate_reply(profile, memories, history_messages, mode, payload.message)

    now = datetime.now(timezone.utc).isoformat()
    history_messages.append({"role": "user", "content": payload.message, "at": now})
    history_messages.append({"role": "assistant", "content": reply, "at": now})
    vault.state["conversations"][mode] = history_messages[-200:]
    vault.save()
    return {"reply": reply, "mode": mode, "source": source, "learned": learned}
