"""Adaptador Telegram da Freya.

O bot usa a mesma companhia e a mesma memória do navegador.
Pareamento por código gerado na interface web; só chats vinculados conversam.
O token do bot fica em variável de ambiente, nunca no cofre.
"""

from __future__ import annotations

import json
import os
import secrets
import time
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable

from .service import AdultModeDisabled, process_chat
from .vault import Vault
from .voice import transcribe_audio

API_BASE = "https://api.telegram.org"


def telegram_state(vault: Vault) -> dict[str, Any]:
    return vault.state.setdefault(
        "telegram",
        {"pairing_code": None, "linked_chats": {}, "last_update_id": 0},
    )


def new_pairing_code(vault: Vault) -> str:
    code = secrets.token_hex(3).upper()
    state = telegram_state(vault)
    state["pairing_code"] = code
    vault.save()
    return code


class TelegramBot:
    def __init__(
        self,
        vault: Vault,
        token: str | None = None,
        sender: Callable[[int, str], None] | None = None,
    ):
        self.vault = vault
        self.token = token or os.environ.get("FREYA_TELEGRAM_TOKEN", "")
        self._sender = sender

    def api(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        request = urllib.request.Request(
            f"{API_BASE}/bot{self.token}/{method}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=40) as response:
            return json.loads(response.read().decode("utf-8"))

    def send(self, chat_id: int, text: str) -> None:
        if self._sender:
            self._sender(chat_id, text)
            return
        for start in range(0, len(text), 4000):
            self.api(
                "sendMessage",
                {"chat_id": chat_id, "text": text[start : start + 4000]},
            )

    def download_file(self, file_id: str) -> bytes:
        info = self.api("getFile", {"file_id": file_id})
        file_path = info["result"]["file_path"]
        url = f"{API_BASE}/file/bot{self.token}/{file_path}"
        with urllib.request.urlopen(url, timeout=40) as response:
            return response.read()

    def handle_update(self, update: dict[str, Any]) -> None:
        message = update.get("message") or {}
        chat_id = (message.get("chat") or {}).get("id")
        if chat_id is None:
            return
        state = telegram_state(self.vault)
        linked = state.setdefault("linked_chats", {})
        text = (message.get("text") or "").strip()

        if text.startswith("/vincular"):
            code = text.split(maxsplit=1)[1].strip().upper() if " " in text else ""
            if state.get("pairing_code") and code == state["pairing_code"]:
                linked[str(chat_id)] = {"mode": "companhia", "linked_at": datetime.now(timezone.utc).isoformat()}
                state["pairing_code"] = None
                self.vault.save()
                self.send(chat_id, "Vinculado 💛 Agora você conversa comigo por aqui, com a mesma memória do PC.")
            else:
                self.send(chat_id, "Código inválido. Gere um novo na interface web da Freya.")
            return

        if str(chat_id) not in linked:
            self.send(
                chat_id,
                "Oi! Para conversar comigo, gere um código de pareamento na "
                "interface web da Freya e envie: /vincular CODIGO",
            )
            return

        chat_state = linked[str(chat_id)]
        if text in {"/start", "/companhia"}:
            chat_state["mode"] = "companhia"
            self.vault.save()
            self.send(chat_id, "Modo companhia 💛 Me conta, como você tá?")
            return
        if text == "/assistente":
            chat_state["mode"] = "assistente"
            self.vault.save()
            self.send(chat_id, "Modo assistente ligado. O que vamos organizar?")
            return
        if text == "/intimo":
            profile = self.vault.state["profile"]
            if profile.get("adult_enabled") and profile.get("adult_confirmed_18"):
                chat_state["mode"] = "intimo"
                self.vault.save()
                self.send(chat_id, "Modo íntimo 18+ ligado. Palavra de pausa encerra na hora.")
            else:
                self.send(chat_id, "Modo íntimo desativado. Ative na interface web confirmando ser maior de 18 anos.")
            return
        if text == "/memorias":
            memories = [
                m for m in self.vault.state.get("memories", [])
                if m["scope"] == "pessoal" and m.get("status", "ativa") == "ativa"
            ]
            if not memories:
                self.send(chat_id, "Ainda não guardei nenhuma memória pessoal.")
            else:
                self.send(chat_id, "\n".join(f"- {m['text']}" for m in memories[-20:]))
            return

        if message.get("voice"):
            try:
                audio = self.download_file(message["voice"]["file_id"])
                text = transcribe_audio(audio, self.vault.state["profile"]) or ""
            except Exception:
                text = ""
            if not text:
                self.send(chat_id, "Recebi seu áudio 💛 Para eu entender por voz, configure o reconhecimento de voz nas configurações.")
                return
        elif message.get("photo"):
            caption = (message.get("caption") or "").strip()
            text = caption or "Te mandei uma foto. Me fala o que você quer que eu veja nela?"
            self.send(chat_id, "Recebi sua foto 💛")
        elif not text:
            return

        try:
            result = process_chat(self.vault, text, chat_state.get("mode", "companhia"))
        except AdultModeDisabled as exc:
            self.send(chat_id, str(exc))
            return
        chat_state["mode"] = result["mode"]
        self.vault.save()
        self.send(chat_id, result["reply"])

    def poll_forever(self) -> None:
        if not self.token:
            raise RuntimeError("Defina FREYA_TELEGRAM_TOKEN com o token do bot.")
        state = telegram_state(self.vault)
        offset = int(state.get("last_update_id", 0)) + 1
        while True:
            try:
                data = self.api(
                    "getUpdates", {"offset": offset, "timeout": 30}
                )
                for update in data.get("result", []):
                    offset = int(update["update_id"]) + 1
                    state["last_update_id"] = int(update["update_id"])
                    self.handle_update(update)
                self.vault.save()
            except Exception:
                time.sleep(5)
