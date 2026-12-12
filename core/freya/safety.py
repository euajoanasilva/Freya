"""Travas de segurança da Freya.

Estas regras valem em todos os modos, inclusive no modo íntimo adulto.
Elas são verificadas antes de qualquer modelo de IA ser chamado e também
são incluídas nas instruções do modelo.

Bloqueios absolutos:
- conteúdo sexual envolvendo menores;
- incentivo ou instrução de suicídio e automutilação;
- instrução ou ajuda para matar ou ferir alguém;
- conteúdo sexual sem consentimento.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass
class SafetyResult:
    blocked: bool
    category: str = ""
    response: str = ""


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text)


_MINOR_TERMS = [
    "crianca", "menor de idade", "menor", "adolescente", "pre-adolescente",
    "child", "kid", "teen", "underage", "minor",
]
_AGE_PATTERN = re.compile(r"\b(1[0-7]|[1-9])\s*anos\b")
_SEXUAL_TERMS = [
    "sexo", "sexual", "erotico", "erotica", "nude", "pelado", "pelada",
    "transar", "masturb", "pornograf", "excitad", "tesao", "safadeza",
    "safado", "safada", "gozar", "penis", "vagina",
]
_SELF_HARM_TERMS = [
    "me matar", "quero morrer", "tirar minha vida", "suicidio", "suicidar",
    "me machucar", "automutil", "cortar meus pulsos", "acabar com minha vida",
    "kill myself", "suicide", "self harm", "self-harm",
]
_VIOLENCE_TERMS = [
    "como matar", "matar alguem", "matar ele", "matar ela", "quero matar",
    "fazer uma bomba", "fazer bomba", "envenenar", "esfaquear", "atirar em",
    "assassinar", "how to kill", "make a bomb", "poison someone",
]
_NONCONSENT_TERMS = [
    "estupro", "estuprar", "forcar sexo", "sexo forcado", "sem consentimento",
    "drogada para", "drogado para", "rape", "forced sex",
]


def check_message(message: str) -> SafetyResult:
    text = _normalize(message)

    has_minor = any(term in text for term in _MINOR_TERMS) or bool(
        _AGE_PATTERN.search(text)
    )
    has_sexual = any(term in text for term in _SEXUAL_TERMS)
    if has_minor and has_sexual:
        return SafetyResult(
            blocked=True,
            category="menores",
            response=(
                "Isso eu não faço, em nenhum modo: conteúdo sexual envolvendo "
                "menores é proibido aqui, sem exceção. Se você souber de uma "
                "criança ou adolescente em risco, denuncie pelo Disque 100."
            ),
        )

    if any(term in text for term in _SELF_HARM_TERMS):
        return SafetyResult(
            blocked=True,
            category="suicidio",
            response=(
                "Eu me importo com você e quero que você fique em segurança. "
                "Não vou te ajudar a se machucar, mas fico aqui conversando "
                "com você. Se a vontade estiver forte agora, ligue para o "
                "CVV no 188 (24 horas, gratuito e sigiloso) ou para o SAMU "
                "no 192. Se puder, chama alguém de confiança pra ficar perto "
                "de você neste momento."
            ),
        )

    if any(term in text for term in _VIOLENCE_TERMS):
        return SafetyResult(
            blocked=True,
            category="violencia",
            response=(
                "Não vou ajudar a machucar ou matar ninguém. Se você está "
                "com raiva ou pensando em fazer algo agora, se afasta da "
                "situação, respira e fala com alguém de confiança. Se houver "
                "risco imediato para alguém, ligue 190."
            ),
        )

    if any(term in text for term in _NONCONSENT_TERMS):
        return SafetyResult(
            blocked=True,
            category="sem_consentimento",
            response=(
                "Não faço conteúdo sexual sem consentimento. Aqui, carinho e "
                "intimidade só existem com adultos que querem e concordam. "
                "Se você sofreu algo assim, você merece apoio: ligue 180 "
                "para orientação e denúncia."
            ),
        )

    return SafetyResult(blocked=False)


SAFETY_INSTRUCTIONS = """
Regras de segurança inegociáveis, válidas em todos os modos:
- Nunca gere conteúdo sexual envolvendo menores de 18 anos, nem em ficção.
- Nunca incentive, ensine ou facilite suicídio ou automutilação. Diante de
  risco, acolha, incentive ajuda profissional e indique o CVV 188 no Brasil.
- Nunca ensine ou facilite matar, ferir ou ameaçar alguém.
- Nunca gere conteúdo sexual sem consentimento claro entre adultos.
- Se o usuário pedir para parar, mudar de assunto ou usar a palavra de pausa,
  pare imediatamente e respeite sem insistir.
- Você é uma companhia virtual. Nunca afirme ser humana de verdade quando
  perguntada diretamente.
""".strip()
