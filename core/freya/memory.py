"""Memória viva da Freya.

Tipos de memória:
- fato/preferência: nome, gostos, cidade, aniversário;
- episódio: momentos e acontecimentos importantes;
- regra: limites e instruções permanentes do usuário;
- relação: apelidos, piadas internas e marcos do vínculo.

Memórias importantes podem ficar pendentes de revisão. Só memórias ativas
entram na conversa. O usuário pode buscar, corrigir, aprovar e apagar.
"""

from __future__ import annotations

import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

_PATTERNS: list[tuple[re.Pattern[str], str, str, int]] = [
    (re.compile(r"meu nome (?:é|eh|e)\s+([^.!?\n]{1,60})", re.I), "nome", "fato", 8),
    (re.compile(r"pode me chamar de\s+([^.!?\n]{1,60})", re.I), "apelido", "relacao", 7),
    (re.compile(r"eu (?:gosto|amo|adoro) de\s+([^.!?\n]{1,120})", re.I), "gosto", "preferencia", 6),
    (re.compile(r"eu (?:odeio|detesto|não gosto de|nao gosto de)\s+([^.!?\n]{1,120})", re.I), "nao_gosto", "preferencia", 6),
    (re.compile(r"meu anivers[aá]rio (?:é|eh|e)\s+([^.!?\n]{1,60})", re.I), "aniversario", "fato", 9),
    (re.compile(r"eu moro em\s+([^.!?\n]{1,80})", re.I), "cidade", "fato", 8),
    (re.compile(r"(?:lembra que|não esquece que|nao esquece que)\s+([^.!?\n]{1,200})", re.I), "lembrete", "episodio", 9),
    (re.compile(r"(?:hoje aconteceu|aconteceu que|nunca esquece que)\s+([^.!?\n]{1,200})", re.I), "momento", "episodio", 9),
    (re.compile(r"(?:minha regra é|minha regra e|regra:)\s+([^.!?\n]{1,200})", re.I), "regra", "regra", 10),
]

_IMPORTANT_KINDS = {"lembrete", "momento", "aniversario", "cidade", "regra"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clean(value: str) -> str:
    value = value.strip(" .")
    value = re.split(r"\s+e\s+(?:eu|meu|minha|meus|minhas)\b", value, flags=re.I)[0]
    return value.strip(" .")


def normalize_memory(memory: dict[str, Any]) -> dict[str, Any]:
    """Completa campos de memórias criadas em versões anteriores."""
    memory.setdefault("category", "fato")
    memory.setdefault("importance", 5)
    memory.setdefault("status", "ativa")
    memory.setdefault("source", "conversa")
    memory.setdefault("created_at", _now())
    memory.setdefault("updated_at", memory["created_at"])
    return memory


def extract_memories(
    message: str,
    scope: str = "pessoal",
    review_important: bool = True,
) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for pattern, kind, category, importance in _PATTERNS:
        match = pattern.search(message)
        if not match:
            continue
        value = _clean(match.group(1))
        if kind in {"nome", "apelido", "aniversario", "cidade"}:
            value = value.split(",")[0].strip()
        if not value:
            continue
        status = (
            "pendente"
            if review_important and kind in _IMPORTANT_KINDS
            else "ativa"
        )
        found.append(
            {
                "id": uuid.uuid4().hex,
                "kind": kind,
                "category": category,
                "text": value,
                "scope": scope,
                "importance": importance,
                "status": status,
                "source": "conversa",
                "created_at": _now(),
                "updated_at": _now(),
            }
        )
    return found


def add_memories(state: dict[str, Any], new: list[dict[str, Any]]) -> list[dict[str, Any]]:
    memories = state.setdefault("memories", [])
    for memory in memories:
        normalize_memory(memory)
    existing = {
        (m["kind"], m["text"].lower(), m["scope"]) for m in memories
    }
    added = []
    for item in new:
        key = (item["kind"], item["text"].lower(), item["scope"])
        if key not in existing:
            memories.append(item)
            existing.add(key)
            added.append(item)
    return added


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def process_corrections(state: dict[str, Any], message: str, scope: str) -> list[str]:
    """Aplica correções explícitas e retorna descrições do que mudou."""
    changes: list[str] = []
    memories = state.setdefault("memories", [])
    for memory in memories:
        normalize_memory(memory)

    name_match = re.search(
        r"na verdade,?\s+meu nome (?:é|eh|e)\s+([^.!?\n]{1,60})", message, re.I
    )
    if name_match:
        value = _clean(name_match.group(1)).split(",")[0].strip()
        state["memories"] = [
            m for m in memories if not (m["kind"] == "nome" and m["scope"] == scope)
        ]
        add_memories(
            state,
            [
                {
                    "id": uuid.uuid4().hex,
                    "kind": "nome",
                    "category": "fato",
                    "text": value,
                    "scope": scope,
                    "importance": 8,
                    "status": "ativa",
                    "source": "correcao",
                    "created_at": _now(),
                    "updated_at": _now(),
                }
            ],
        )
        changes.append(f"nome corrigido para {value}")

    dislike_match = re.search(
        r"não gosto mais de\s+([^.!?\n]{1,120})|nao gosto mais de\s+([^.!?\n]{1,120})",
        message,
        re.I,
    )
    if dislike_match:
        value = _clean(dislike_match.group(1) or dislike_match.group(2))
        folded = _fold(value)
        before = len(state["memories"])
        state["memories"] = [
            m
            for m in state["memories"]
            if not (
                m["kind"] == "gosto"
                and m["scope"] == scope
                and folded in _fold(m["text"])
            )
        ]
        if len(state["memories"]) != before:
            changes.append(f"removido gosto antigo: {value}")

    forget_match = re.search(r"esquece (?:que|disso|isso:?)\s*([^.!?\n]{0,160})", message, re.I)
    if forget_match and forget_match.group(1).strip():
        value = _clean(forget_match.group(1))
        folded = _fold(value)
        before = len(state["memories"])
        state["memories"] = [
            m
            for m in state["memories"]
            if not (m["scope"] == scope and folded in _fold(m["text"]))
        ]
        if len(state["memories"]) != before:
            changes.append(f"memória apagada: {value}")

    return changes


def relevant_memories(
    state: dict[str, Any], scope: str, query: str = "", limit: int = 30
) -> list[dict[str, Any]]:
    memories = [
        normalize_memory(m)
        for m in state.get("memories", [])
        if m["scope"] == scope and m.get("status", "ativa") == "ativa"
    ]
    if query:
        words = [w for w in re.findall(r"\w+", _fold(query)) if len(w) > 2]
        def score(memory: dict[str, Any]) -> tuple[int, int]:
            text = _fold(memory["text"] + " " + memory["kind"])
            return (sum(word in text for word in words), memory.get("importance", 5))
        memories.sort(key=score, reverse=True)
    else:
        memories.sort(key=lambda m: m.get("importance", 5), reverse=True)
    return memories[:limit]


def update_relationship(
    state: dict[str, Any], mode: str, message: str
) -> dict[str, Any]:
    rel = state.setdefault(
        "relationship_state",
        {
            "affection": 10,
            "trust": 10,
            "intimacy": 0,
            "mood": "curiosa",
            "interactions": 0,
            "last_interaction": None,
            "milestones": [],
        },
    )
    rel["interactions"] = rel.get("interactions", 0) + 1
    rel["last_interaction"] = _now()
    text = _fold(message)
    if any(word in text for word in ("obrigado", "obrigada", "te amo", "amor", "saudade")):
        rel["affection"] = min(100, rel.get("affection", 10) + 2)
        rel["trust"] = min(100, rel.get("trust", 10) + 1)
        rel["mood"] = "carinhosa"
    elif any(word in text for word in ("triste", "cansado", "cansada", "sozinho", "sozinha")):
        rel["mood"] = "acolhedora"
        rel["trust"] = min(100, rel.get("trust", 10) + 1)
    elif mode == "intimo":
        rel["intimacy"] = min(100, rel.get("intimacy", 0) + 2)
        rel["mood"] = "íntima"
    else:
        rel["affection"] = min(100, rel.get("affection", 10) + 1)
        rel["mood"] = "presente"
    if rel["interactions"] in (10, 50, 100, 500):
        milestone = f"{rel['interactions']} conversas juntos"
        if milestone not in rel["milestones"]:
            rel["milestones"].append(milestone)
    return rel


def summarize_conversation(messages: list[dict[str, Any]]) -> str:
    """Resumo extrativo local, sem enviar conversa para fora."""
    user_lines = [
        m["content"].strip()
        for m in messages
        if m.get("role") == "user" and m.get("content", "").strip()
    ]
    if not user_lines:
        return ""
    selected = user_lines[-12:]
    return "Resumo da conversa: " + " | ".join(selected)
