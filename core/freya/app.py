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

from fastapi import Cookie, FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .brain import MODES, generate_reply
from .memory import (
    add_memories,
    extract_memories,
    normalize_memory,
    process_corrections,
    relevant_memories,
    summarize_conversation,
    update_relationship,
)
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
    memory_review_enabled: bool = True
    model_provider: Literal["demonstracao", "openai_compativel"] = "demonstracao"
    model_base_url: str = "http://127.0.0.1:1234/v1"
    model_name: str = ""


class SetupRequest(BaseModel):
    password: str
    profile: Profile


class LoginRequest(BaseModel):
    password: str


class MemoryRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    kind: str = "manual"
    category: str = "fato"
    scope: Literal["pessoal", "intimo"] = "pessoal"
    importance: int = Field(default=7, ge=0, le=10)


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
        "relationship_state": {
            "affection": 10,
            "trust": 10,
            "intimacy": 0,
            "mood": "curiosa",
            "interactions": 0,
            "last_interaction": None,
            "milestones": [],
        },
        "summaries": {"companhia": [], "assistente": [], "intimo": []},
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
    scope: str = "pessoal",
    q: str = "",
    status: str = "",
    freya_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    memories = [
        normalize_memory(m)
        for m in vault.state.get("memories", [])
        if m["scope"] == scope
    ]
    if status:
        memories = [m for m in memories if m.get("status") == status]
    if q:
        folded = q.lower()
        memories = [
            m for m in memories
            if folded in m["text"].lower() or folded in m["kind"].lower()
        ]
    memories.sort(key=lambda m: (m.get("status") != "pendente", -m.get("importance", 5)))
    return {"memories": memories}


@app.post("/api/memories")
def create_memory(
    payload: MemoryRequest, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    now = datetime.now(timezone.utc).isoformat()
    memory = {
        "id": secrets.token_hex(16),
        "kind": payload.kind,
        "category": payload.category,
        "text": payload.text.strip(),
        "scope": payload.scope,
        "importance": payload.importance,
        "status": "ativa",
        "source": "manual",
        "created_at": now,
        "updated_at": now,
    }
    add_memories(vault.state, [memory])
    vault.save()
    return {"ok": True, "memory": memory}


@app.put("/api/memories/{memory_id}")
def update_memory(
    memory_id: str,
    payload: MemoryRequest,
    freya_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    for memory in vault.state.get("memories", []):
        if memory["id"] == memory_id:
            memory.update(
                text=payload.text.strip(),
                kind=payload.kind,
                category=payload.category,
                importance=payload.importance,
                updated_at=datetime.now(timezone.utc).isoformat(),
            )
            vault.save()
            return {"ok": True, "memory": normalize_memory(memory)}
    raise HTTPException(status_code=404, detail="Memória não encontrada.")


@app.post("/api/memories/{memory_id}/approve")
def approve_memory(
    memory_id: str, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    for memory in vault.state.get("memories", []):
        if memory["id"] == memory_id:
            memory["status"] = "ativa"
            memory["updated_at"] = datetime.now(timezone.utc).isoformat()
            vault.save()
            return {"ok": True, "memory": normalize_memory(memory)}
    raise HTTPException(status_code=404, detail="Memória não encontrada.")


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


@app.get("/api/relationship")
def relationship(freya_session: str | None = Cookie(default=None)) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    return {"relationship": vault.state.get("relationship_state", {})}


@app.get("/api/summaries")
def summaries(
    mode: str = "companhia", freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    if mode not in MODES:
        raise HTTPException(status_code=400, detail="Modo inválido.")
    vault = _require_vault(freya_session)
    return {"summaries": vault.state.get("summaries", {}).get(mode, [])}


@app.post("/api/summaries/generate")
def generate_summary(
    mode: str = "companhia", freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    if mode not in MODES:
        raise HTTPException(status_code=400, detail="Modo inválido.")
    vault = _require_vault(freya_session)
    messages = vault.state["conversations"].get(mode, [])
    text = summarize_conversation(messages)
    if not text:
        raise HTTPException(status_code=400, detail="Ainda não há conversa para resumir.")
    item = {
        "id": secrets.token_hex(16),
        "mode": mode,
        "text": text,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    vault.state.setdefault("summaries", {}).setdefault(mode, []).append(item)
    vault.save()
    return {"ok": True, "summary": item}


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


@app.post("/api/vault/import")
async def import_vault(
    response: Response,
    password: str = Form(...),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    content = await file.read()
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Arquivo de cofre muito grande.")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = DATA_DIR / "importacao.freya.tmp"
    tmp_path.write_bytes(content)
    try:
        imported = Vault.open(tmp_path, password)
    except VaultError as exc:
        tmp_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    imported.path = VAULT_PATH
    imported.save()
    tmp_path.unlink(missing_ok=True)
    _sessions.clear()
    _start_session(response, imported)
    return {"ok": True, "profile": imported.state["profile"]}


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
    corrections: list[str] = []
    if profile.get("learning_enabled", True):
        corrections = process_corrections(vault.state, payload.message, scope)
        learned = add_memories(
            vault.state,
            extract_memories(
                payload.message,
                scope,
                review_important=profile.get("memory_review_enabled", True),
            ),
        )

    memories = relevant_memories(vault.state, scope, payload.message)
    history_messages = vault.state["conversations"].setdefault(mode, [])
    reply, source = generate_reply(profile, memories, history_messages, mode, payload.message, vault.state.get("relationship_state"))

    now = datetime.now(timezone.utc).isoformat()
    history_messages.append({"role": "user", "content": payload.message, "at": now})
    history_messages.append({"role": "assistant", "content": reply, "at": now})
    if len(history_messages) > 60:
        summary_text = summarize_conversation(history_messages[:-20])
        if summary_text:
            vault.state.setdefault("summaries", {}).setdefault(mode, []).append(
                {
                    "id": secrets.token_hex(16),
                    "mode": mode,
                    "text": summary_text,
                    "created_at": now,
                }
            )
        history_messages = history_messages[-40:]
    vault.state["conversations"][mode] = history_messages
    relationship_state = update_relationship(vault.state, mode, payload.message)
    vault.save()
    return {
        "reply": reply,
        "mode": mode,
        "source": source,
        "learned": learned,
        "corrections": corrections,
        "relationship": relationship_state,
    }
