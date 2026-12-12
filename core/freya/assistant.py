"""Assistente da Freya: lembretes, tarefas e ações com aprovação."""

from __future__ import annotations

import json
import os
import secrets
import urllib.request
from datetime import datetime, timezone
from typing import Any

from .vault import Vault


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def assistant_state(vault: Vault) -> dict[str, Any]:
    return vault.state.setdefault(
        "assistant", {"reminders": [], "tasks": [], "approvals": []}
    )


def add_reminder(vault: Vault, text: str, due_at: str) -> dict[str, Any]:
    item = {
        "id": secrets.token_hex(16),
        "text": text,
        "due_at": due_at,
        "done": False,
        "created_at": _now(),
    }
    assistant_state(vault)["reminders"].append(item)
    vault.save()
    return item


def add_task(vault: Vault, text: str) -> dict[str, Any]:
    item = {
        "id": secrets.token_hex(16),
        "text": text,
        "done": False,
        "created_at": _now(),
    }
    assistant_state(vault)["tasks"].append(item)
    vault.save()
    return item


def due_reminders(vault: Vault) -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc)
    due = []
    for item in assistant_state(vault)["reminders"]:
        if item.get("done"):
            continue
        try:
            due_at = datetime.fromisoformat(item["due_at"].replace("Z", "+00:00"))
        except ValueError:
            continue
        if due_at.tzinfo is None:
            due_at = due_at.replace(tzinfo=timezone.utc)
        if due_at <= now:
            due.append(item)
    return due


def request_approval(
    vault: Vault, action: str, description: str, payload: dict[str, Any]
) -> dict[str, Any]:
    item = {
        "id": secrets.token_hex(16),
        "action": action,
        "description": description,
        "payload": payload,
        "status": "pendente",
        "created_at": _now(),
    }
    assistant_state(vault)["approvals"].append(item)
    vault.save()
    return item


def _github_request(path: str, method: str = "GET", payload: Any = None) -> Any:
    token = os.environ.get("FREYA_GITHUB_TOKEN", "")
    if not token:
        raise RuntimeError("GitHub não configurado (FREYA_GITHUB_TOKEN).")
    request = urllib.request.Request(
        f"https://api.github.com{path}",
        data=json.dumps(payload).encode("utf-8") if payload is not None else None,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Freya",
        },
        method=method,
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def github_summary() -> dict[str, Any]:
    user = _github_request("/user")
    repos = _github_request("/user/repos?per_page=10&sort=updated")
    return {
        "login": user.get("login"),
        "repositories": [
            {"name": repo["full_name"], "updated_at": repo["updated_at"]}
            for repo in repos
        ],
    }


def execute_approved(vault: Vault, approval_id: str) -> dict[str, Any]:
    for item in assistant_state(vault)["approvals"]:
        if item["id"] != approval_id:
            continue
        if item["status"] != "pendente":
            raise RuntimeError("Esta ação já foi decidida.")
        if item["action"] == "github_issue":
            payload = item["payload"]
            result = _github_request(
                f"/repos/{payload['owner']}/{payload['repo']}/issues",
                method="POST",
                payload={"title": payload["title"], "body": payload.get("body", "")},
            )
            item["status"] = "executada"
            item["result_url"] = result.get("html_url", "")
        else:
            # Ações sem integração configurada ficam registradas como aprovadas
            # para execução manual, nunca são fingidas como feitas.
            item["status"] = "aprovada_manual"
        item["decided_at"] = _now()
        vault.save()
        return item
    raise RuntimeError("Aprovação não encontrada.")


def reject_approval(vault: Vault, approval_id: str) -> dict[str, Any]:
    for item in assistant_state(vault)["approvals"]:
        if item["id"] == approval_id:
            item["status"] = "recusada"
            item["decided_at"] = _now()
            vault.save()
            return item
    raise RuntimeError("Aprovação não encontrada.")
