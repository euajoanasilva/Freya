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
from fastapi.responses import FileResponse, Response as RawResponse
from pydantic import BaseModel, Field

from .assistant import (
    add_reminder,
    add_task,
    assistant_state,
    due_reminders,
    execute_approved,
    github_summary,
    reject_approval,
    request_approval,
)
from .brain import MODES
from .service import AdultModeDisabled, process_chat
from .shared_library import delete_library_item, search_library
from .telegram_bot import TelegramBot, new_pairing_code, telegram_state
from .voice import synthesize_speech, transcribe_audio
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


def vault_path_for(username: str = "principal") -> Path:
    clean = "".join(c for c in username.lower() if c.isalnum() or c in "-_")[:40]
    if not clean or clean == "principal":
        return VAULT_PATH
    return DATA_DIR / "users" / f"{clean}.freya"

app = FastAPI(title="Freya Core", version="1.0.0")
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
    share_general_learning: bool = True
    telegram_enabled: bool = False
    proactive_start_hour: int = Field(default=8, ge=0, le=23)
    proactive_end_hour: int = Field(default=22, ge=0, le=23)
    voice_base_url: str = ""
    stt_model: str = "whisper-1"
    tts_model: str = "tts-1"
    voice_name: str = "alloy"
    avatar_emoji: str = "✦"
    avatar_image: str = ""
    theme: str = "roxo"


class SetupRequest(BaseModel):
    password: str
    profile: Profile
    username: str = "principal"


class LoginRequest(BaseModel):
    password: str
    username: str = "principal"


class MemoryRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    kind: str = "manual"
    category: str = "fato"
    scope: Literal["pessoal", "intimo"] = "pessoal"
    importance: int = Field(default=7, ge=0, le=10)


class ReminderRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    due_at: str


class TaskRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class ApprovalRequest(BaseModel):
    action: str
    description: str
    payload: dict[str, Any] = {}


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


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
        "configured": Vault.exists(VAULT_PATH)
        or (DATA_DIR / "users").exists()
        and any((DATA_DIR / "users").glob("*.freya")),
        "unlocked": bool(freya_session and freya_session in _sessions),
    }


@app.post("/api/setup")
def setup(payload: SetupRequest, response: Response) -> dict[str, Any]:
    _validate_profile(payload.profile)
    try:
        vault = Vault.create(vault_path_for(payload.username), payload.password, _new_state(payload.profile))
    except VaultError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _start_session(response, vault)
    return {"ok": True, "profile": vault.state["profile"]}


@app.post("/api/login")
def login(payload: LoginRequest, response: Response) -> dict[str, Any]:
    path = vault_path_for(payload.username)
    if not Vault.exists(path):
        raise HTTPException(status_code=404, detail="Nenhum cofre configurado ainda.")
    try:
        vault = Vault.open(path, payload.password)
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
    vault = _require_vault(freya_session)
    return FileResponse(
        vault.path,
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
    try:
        return process_chat(vault, payload.message, payload.mode)
    except AdultModeDisabled as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.post("/api/telegram/pairing-code")
def telegram_pairing_code(
    freya_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    return {"code": new_pairing_code(vault)}


@app.get("/api/telegram/status")
def telegram_status(
    freya_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    state = telegram_state(vault)
    return {
        "linked_chats": len(state.get("linked_chats", {})),
        "token_configured": bool(os.environ.get("FREYA_TELEGRAM_TOKEN")),
    }


@app.post("/api/proactive/run")
def proactive_run(
    freya_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    profile = vault.state["profile"]
    sent = []
    reminders = due_reminders(vault)
    messages = [f"Lembrete: {item['text']}" for item in reminders]
    hour = datetime.now().hour
    if (
        profile.get("proactive_enabled")
        and profile.get("proactive_start_hour", 8) <= hour <= profile.get("proactive_end_hour", 22)
        and not messages
    ):
        name = profile.get("companion_name") or "Freya"
        messages.append(f"Oi, sou a {name}. Passei só pra saber como você tá 💛")
    state = telegram_state(vault)
    if messages and state.get("linked_chats"):
        bot = TelegramBot(vault)
        for chat_id in state["linked_chats"]:
            for text in messages:
                bot.send(int(chat_id), text)
                sent.append(text)
    for item in reminders:
        item["done"] = True
    vault.save()
    return {"ok": True, "messages": messages, "sent": sent}


@app.get("/api/library")
def library(q: str = "", freya_session: str | None = Cookie(default=None)) -> dict[str, Any]:
    _require_vault(freya_session)
    return {"items": search_library(q)}


@app.delete("/api/library/{item_id}")
def delete_library(
    item_id: str, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    _require_vault(freya_session)
    if not delete_library_item(item_id):
        raise HTTPException(status_code=404, detail="Item não encontrado.")
    return {"ok": True}


@app.post("/api/voice/transcribe")
async def voice_transcribe(
    file: UploadFile = File(...),
    freya_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    audio = await file.read()
    text = transcribe_audio(audio, vault.state["profile"])
    if not text:
        raise HTTPException(
            status_code=400,
            detail="Reconhecimento de voz não configurado ou áudio não entendido.",
        )
    return {"text": text}


@app.post("/api/voice/speak")
def voice_speak(
    payload: SpeakRequest, freya_session: str | None = Cookie(default=None)
) -> RawResponse:
    vault = _require_vault(freya_session)
    audio = synthesize_speech(payload.text, vault.state["profile"])
    if not audio:
        raise HTTPException(status_code=400, detail="Síntese de voz não configurada.")
    return RawResponse(content=audio, media_type="audio/mpeg")


@app.get("/api/assistant")
def assistant(freya_session: str | None = Cookie(default=None)) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    return assistant_state(vault)


@app.post("/api/assistant/reminders")
def create_reminder(
    payload: ReminderRequest, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    return {"ok": True, "reminder": add_reminder(vault, payload.text, payload.due_at)}


@app.post("/api/assistant/tasks")
def create_task(
    payload: TaskRequest, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    return {"ok": True, "task": add_task(vault, payload.text)}


@app.post("/api/assistant/approvals")
def create_approval(
    payload: ApprovalRequest, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    return {
        "ok": True,
        "approval": request_approval(
            vault, payload.action, payload.description, payload.payload
        ),
    }


@app.post("/api/assistant/approvals/{approval_id}/approve")
def approve_action(
    approval_id: str, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    try:
        return {"ok": True, "approval": execute_approved(vault, approval_id)}
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/assistant/approvals/{approval_id}/reject")
def reject_action(
    approval_id: str, freya_session: str | None = Cookie(default=None)
) -> dict[str, Any]:
    vault = _require_vault(freya_session)
    try:
        return {"ok": True, "approval": reject_approval(vault, approval_id)}
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/assistant/github")
def assistant_github(
    freya_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    _require_vault(freya_session)
    try:
        return github_summary()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
