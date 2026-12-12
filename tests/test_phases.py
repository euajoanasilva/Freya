import os
import sys
import tempfile
from pathlib import Path

os.environ["FREYA_DATA_DIR"] = tempfile.mkdtemp(prefix="freya-phases-")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))

from freya.assistant import add_reminder, add_task, due_reminders, request_approval
from freya.research import is_sensitive_query, research_allowed
from freya.shared_library import maybe_share_research, search_library
from freya.telegram_bot import TelegramBot, new_pairing_code
from freya.vault import Vault


def make_vault(tmp_path, name="Luna"):
    state = {
        "profile": {
            "user_name": "Joana",
            "companion_name": name,
            "adult_enabled": False,
            "adult_confirmed_18": False,
            "learning_enabled": True,
            "memory_review_enabled": True,
            "internet_mode": "quando_pedir",
            "model_provider": "demonstracao",
        },
        "memories": [],
        "conversations": {"companhia": [], "assistente": [], "intimo": []},
    }
    return Vault.create(tmp_path / f"{name}.freya", "senha-forte-123", state)


def test_telegram_pareamento_e_conversa_mesma_memoria(tmp_path):
    vault = make_vault(tmp_path)
    sent = []
    bot = TelegramBot(vault, token="teste", sender=lambda chat, text: sent.append(text))
    code = new_pairing_code(vault)
    bot.handle_update({"message": {"chat": {"id": 42}, "text": f"/vincular {code}"}})
    bot.handle_update({"message": {"chat": {"id": 42}, "text": "eu gosto de anime"}})
    assert any("Vinculado" in text for text in sent)
    assert any(m["text"] == "anime" for m in vault.state["memories"])


def test_telegram_sem_vinculo_nao_conversa(tmp_path):
    vault = make_vault(tmp_path)
    sent = []
    bot = TelegramBot(vault, token="teste", sender=lambda chat, text: sent.append(text))
    bot.handle_update({"message": {"chat": {"id": 99}, "text": "oi"}})
    assert "código de pareamento" in sent[0]


def test_pesquisa_respeita_permissao_e_modo():
    profile = {"internet_mode": "nunca"}
    assert not research_allowed(profile, "pesquisa gatos", "companhia")
    profile = {"internet_mode": "quando_pedir"}
    assert research_allowed(profile, "pesquisa gatos", "companhia")
    assert not research_allowed(profile, "pesquisa gatos", "intimo")


def test_biblioteca_nao_compartilha_tema_sensivel():
    research = [{"title": "Teste", "url": "https://exemplo.com/a", "snippet": "geral"}]
    assert maybe_share_research("meu remédio para doença", research) == []
    assert is_sensitive_query("minha senha")


def test_biblioteca_compartilha_conhecimento_geral():
    research = [
        {
            "title": "Mitologia nórdica",
            "url": "https://exemplo.com/freya",
            "snippet": "Freya é deusa do amor.",
        }
    ]
    added = maybe_share_research("pesquisa mitologia nórdica", research)
    assert added
    assert search_library("Mitologia")


def test_assistente_lembrete_tarefa_e_aprovacao(tmp_path):
    vault = make_vault(tmp_path)
    add_reminder(vault, "beber água", "2000-01-01T00:00:00+00:00")
    add_task(vault, "estudar")
    approval = request_approval(vault, "github_issue", "Criar issue", {"title": "Oi"})
    assert due_reminders(vault)
    assert approval["status"] == "pendente"


def test_cofres_de_usuarios_isolados(tmp_path):
    first = make_vault(tmp_path, "Luna")
    second = make_vault(tmp_path, "Sol")
    first.state["memories"].append(
        {"id": "1", "kind": "gosto", "text": "anime", "scope": "pessoal"}
    )
    first.save()
    reopened = Vault.open(second.path, "senha-forte-123")
    assert reopened.state["memories"] == []
