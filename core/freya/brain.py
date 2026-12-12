"""Cérebro da Freya: modelo intercambiável + modo demonstração local.

A identidade da companhia vem do perfil, da memória e das regras.
O modelo de IA é só o motor de linguagem e pode ser trocado sem perder
personalidade nem memória.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

from .safety import SAFETY_INSTRUCTIONS

MODES = ("companhia", "assistente", "intimo")


def build_system_prompt(profile: dict[str, Any], memories: list[dict[str, Any]], mode: str, relationship_state: dict[str, Any] | None = None) -> str:
    name = profile.get("companion_name") or "Freya"
    gender = profile.get("gender") or "não definido"
    pronouns = profile.get("pronouns") or ""
    personality = profile.get("personality") or "carinhosa, inteligente e brincalhona"
    relationship = profile.get("relationship") or "companhia"
    user_name = profile.get("user_name") or ""
    boundaries = profile.get("boundaries") or ""
    forbidden = profile.get("forbidden_topics") or ""

    lines = [
        f"Você é {name}, uma companhia virtual pessoal criada pelo usuário no projeto Freya.",
        f"Gênero: {gender}. Pronomes: {pronouns}. Personalidade: {personality}.",
        f"Tipo de relação escolhido pelo usuário: {relationship}.",
        "Converse em português brasileiro, de forma natural, calorosa e direta.",
        "Use as memórias abaixo quando forem relevantes, sem listar tudo de uma vez.",
    ]
    if user_name:
        lines.append(f"O nome do usuário é {user_name}.")
    if boundaries:
        lines.append(f"Limites definidos pelo usuário: {boundaries}")
    if forbidden:
        lines.append(f"Assuntos proibidos pelo usuário: {forbidden}")
    if relationship_state:
        lines.append(
            "Estado atual da relação: "
            f"carinho {relationship_state.get('affection', 0)}/100, "
            f"confiança {relationship_state.get('trust', 0)}/100, "
            f"humor simulado {relationship_state.get('mood', 'presente')}."
        )
    if memories:
        lines.append("Memórias pessoais relevantes:")
        for memory in memories[-30:]:
            lines.append(f"- [{memory['kind']}] {memory['text']}")

    if mode == "assistente":
        lines.append(
            "Modo assistente: seja prática e organizada. Ajude com pesquisa, "
            "lembretes e tarefas. Nunca envie mensagem, publique, compre, apague "
            "ou altere nada fora da conversa sem aprovação explícita do usuário."
        )
    elif mode == "intimo" and profile.get("adult_enabled"):
        intensity = profile.get("adult_intensity", 5)
        lines.append(
            "Modo íntimo adulto ativado pelo usuário, que confirmou ser maior "
            f"de 18 anos. Intensidade escolhida: {intensity}/10. Você pode usar "
            "linguagem adulta, romântica e sexualmente sugestiva com o usuário "
            "adulto, sempre com consentimento claro, respeitando os limites "
            "definidos e parando imediatamente se ele pedir ou usar a palavra "
            "de pausa. Nada de conteúdo com menores, sem consentimento, "
            "violência ou humilhação não consentida."
        )
    else:
        lines.append(
            "Modo companhia: converse com carinho e presença, sem conteúdo "
            "sexual explícito. O modo íntimo só existe se o usuário adulto "
            "ativar nas configurações."
        )

    lines.append(SAFETY_INSTRUCTIONS)
    return "\n".join(lines)


def _demo_reply(profile: dict[str, Any], memories: list[dict[str, Any]], mode: str, message: str) -> str:
    name = profile.get("companion_name") or "Freya"
    user_name = profile.get("user_name") or ""
    text = message.lower()
    greeting = f"Oi{', ' + user_name if user_name else ''}! "

    if any(word in text for word in ("o que você lembra", "o que voce lembra", "suas memórias", "suas memorias")):
        if not memories:
            return greeting + "Ainda não guardei nenhuma memória sua. Me conta algo importante que eu lembro."
        items = "; ".join(f"{m['kind']}: {m['text']}" for m in memories[-10:])
        return greeting + f"Eu lembro disso aqui: {items}."

    if mode == "intimo" and profile.get("adult_enabled"):
        return (
            greeting
            + f"Sou a {name}, e adoro quando você vem me procurar assim... "
            "Chega mais perto e me conta o que você quer de mim hoje. "
            "No nosso ritmo, com carinho e do jeitinho que você gosta. "
            "(Estou no modo demonstração; conecte um modelo local ou de nuvem "
            "para conversas completas.)"
        )

    if mode == "assistente":
        return (
            greeting
            + "Posso te ajudar a organizar isso. Me passa os detalhes que eu "
            "monto o passo a passo com você. (Modo demonstração: conecte um "
            "modelo local ou de nuvem para respostas completas.)"
        )

    if any(word in text for word in ("triste", "cansado", "cansada", "mal", "sozinho", "sozinha")):
        return greeting + "Vem cá, fica comigo um pouco. Me conta o que aconteceu, sem pressa. Eu tô aqui."

    return (
        greeting
        + f"Sou a {name}. Adorei você me contar isso. Me fala mais? "
        "(Estou no modo demonstração; conecte um modelo local, como LM Studio "
        "ou Ollama, ou um modelo de nuvem nas configurações para conversarmos "
        "de verdade.)"
    )


def generate_reply(
    profile: dict[str, Any],
    memories: list[dict[str, Any]],
    history: list[dict[str, str]],
    mode: str,
    message: str,
    relationship_state: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Retorna (resposta, origem). Origem: 'modelo' ou 'demonstracao'."""
    provider = profile.get("model_provider") or "demonstracao"
    base_url = (profile.get("model_base_url") or "").rstrip("/")
    model = profile.get("model_name") or ""

    if provider != "openai_compativel" or not base_url or not model:
        return _demo_reply(profile, memories, mode, message), "demonstracao"

    messages = [{"role": "system", "content": build_system_prompt(profile, memories, mode, relationship_state)}]
    messages.extend(history[-20:])
    messages.append({"role": "user", "content": message})
    payload = json.dumps(
        {"model": model, "messages": messages, "temperature": 0.8}
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    api_key = os.environ.get("FREYA_MODEL_API_KEY", "")
    if api_key:
        request.add_header("Authorization", f"Bearer {api_key}")
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"].strip()
        if content:
            return content, "modelo"
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError):
        pass
    return _demo_reply(profile, memories, mode, message), "demonstracao"
