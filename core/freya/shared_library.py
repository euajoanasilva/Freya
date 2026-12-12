"""Biblioteca compartilhada de conhecimento geral do servidor.

Só entram fatos gerais com fonte. Nada pessoal, nenhuma conversa e nenhum
tema sensível são compartilhados.
"""

from __future__ import annotations

import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .research import is_sensitive_query


def library_path() -> Path:
    data_dir = Path(os.environ.get("FREYA_DATA_DIR", "data")).resolve()
    return data_dir / "biblioteca_compartilhada.json"


def load_library() -> list[dict[str, Any]]:
    path = library_path()
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def save_library(items: list[dict[str, Any]]) -> None:
    path = library_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def maybe_share_research(
    query: str, research: list[dict[str, str]]
) -> list[dict[str, Any]]:
    if not research or is_sensitive_query(query):
        return []
    items = load_library()
    known_urls = {item.get("url") for item in items}
    added = []
    for result in research:
        if result["url"] in known_urls:
            continue
        item = {
            "id": secrets.token_hex(16),
            "title": result["title"],
            "url": result["url"],
            "snippet": result["snippet"],
            "source": "pesquisa",
            "status": "ativa",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        items.append(item)
        added.append(item)
    if added:
        save_library(items)
    return added


def search_library(query: str = "") -> list[dict[str, Any]]:
    items = [item for item in load_library() if item.get("status") == "ativa"]
    if query:
        folded = query.lower()
        items = [
            item
            for item in items
            if folded in item["title"].lower() or folded in item["snippet"].lower()
        ]
    return items


def delete_library_item(item_id: str) -> bool:
    items = load_library()
    remaining = [item for item in items if item["id"] != item_id]
    if len(remaining) == len(items):
        return False
    save_library(remaining)
    return True
