"""Pesquisa na internet com fontes, respeitando a permissão do usuário."""

from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Any

_CURRENT_TERMS = (
    "hoje", "agora", "atual", "notícia", "noticia", "preço", "preco",
    "cotação", "cotacao", "tempo em", "clima", "quem ganhou", "resultado",
)
_EXPLICIT_TERMS = ("pesquisa", "pesquise", "procura na internet", "busca na internet", "google")
_SENSITIVE_TERMS = (
    "senha", "endereço", "endereco", "cpf", "doença", "doenca", "remédio",
    "remedio", "sexualidade", "suicídio", "suicidio", "minha localização",
    "minha localizacao",
)


def research_allowed(profile: dict[str, Any], message: str, mode: str) -> bool:
    setting = profile.get("internet_mode", "quando_pedir")
    if setting == "nunca" or mode == "intimo":
        return False
    text = message.lower()
    if any(term in text for term in _EXPLICIT_TERMS):
        return True
    if setting == "quando_precisar" and any(term in text for term in _CURRENT_TERMS):
        return True
    return False


def is_sensitive_query(message: str) -> bool:
    text = message.lower()
    return any(term in text for term in _SENSITIVE_TERMS)


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = False

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip = False

    def handle_data(self, data: str) -> None:
        if not self._skip and data.strip():
            self.parts.append(data.strip())


def fetch_page_text(url: str, limit: int = 4000) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "Freya/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        html = response.read(500_000).decode("utf-8", errors="ignore")
    parser = _TextExtractor()
    parser.feed(html)
    text = re.sub(r"\s+", " ", " ".join(parser.parts))
    return text[:limit]


def _search_searxng(query: str) -> list[dict[str, str]]:
    base = os.environ.get("FREYA_SEARXNG_URL", "").rstrip("/")
    if not base:
        return []
    url = f"{base}/search?" + urllib.parse.urlencode({"q": query, "format": "json"})
    request = urllib.request.Request(url, headers={"User-Agent": "Freya/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))
    return [
        {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "snippet": item.get("content", ""),
        }
        for item in data.get("results", [])[:5]
        if item.get("url")
    ]


def _search_brave(query: str) -> list[dict[str, str]]:
    key = os.environ.get("FREYA_BRAVE_API_KEY", "")
    if not key:
        return []
    url = "https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode(
        {"q": query, "count": 5}
    )
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "X-Subscription-Token": key},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))
    return [
        {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "snippet": item.get("description", ""),
        }
        for item in data.get("web", {}).get("results", [])[:5]
        if item.get("url")
    ]


def search_web(query: str) -> list[dict[str, str]]:
    clean = re.sub(
        r"^(pesquisa|pesquise|procura na internet|busca na internet)\s*:?\s*",
        "",
        query.strip(),
        flags=re.I,
    )
    for provider in (_search_searxng, _search_brave):
        try:
            results = provider(clean)
        except Exception:
            results = []
        if results:
            return results
    return []


def maybe_research(
    profile: dict[str, Any], message: str, mode: str
) -> list[dict[str, str]]:
    if not research_allowed(profile, message, mode):
        return []
    try:
        return search_web(message)
    except Exception:
        return []
