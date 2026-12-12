"""Memória pessoal da Freya: extração simples e controle do usuário."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"meu nome (?:é|eh|e)\s+([^.!?\n]{1,60})", re.I), "nome"),
    (re.compile(r"pode me chamar de\s+([^.!?\n]{1,60})", re.I), "apelido"),
    (re.compile(r"eu (?:gosto|amo|adoro) de\s+([^.!?\n]{1,120})", re.I), "gosto"),
    (re.compile(r"eu (?:odeio|detesto|não gosto de|nao gosto de)\s+([^.!?\n]{1,120})", re.I), "nao_gosto"),
    (re.compile(r"meu anivers[aá]rio (?:é|eh|e)\s+([^.!?\n]{1,60})", re.I), "aniversario"),
    (re.compile(r"eu moro em\s+([^.!?\n]{1,80})", re.I), "cidade"),
    (re.compile(r"lembra que\s+([^.!?\n]{1,200})", re.I), "lembrete"),
]


def extract_memories(message: str, scope: str = "pessoal") -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for pattern, kind in _PATTERNS:
        match = pattern.search(message)
        if match:
            value = match.group(1).strip(" .")
            value = re.split(
                r"\s+e\s+(?:eu|meu|minha|meus|minhas)\b", value, flags=re.I
            )[0].strip(" .")
            if value:
                found.append(
                    {
                        "id": uuid.uuid4().hex,
                        "kind": kind,
                        "text": value,
                        "scope": scope,
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    }
                )
    return found


def add_memories(state: dict[str, Any], new: list[dict[str, Any]]) -> list[dict[str, Any]]:
    memories = state.setdefault("memories", [])
    existing = {(m["kind"], m["text"].lower(), m["scope"]) for m in memories}
    added = []
    for item in new:
        key = (item["kind"], item["text"].lower(), item["scope"])
        if key not in existing:
            memories.append(item)
            existing.add(key)
            added.append(item)
    return added
