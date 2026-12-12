import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))

from freya.memory import (
    add_memories,
    extract_memories,
    process_corrections,
    relevant_memories,
    summarize_conversation,
    update_relationship,
)


def test_memoria_importante_fica_pendente_de_revisao():
    found = extract_memories("lembra que meu aniversário é dia 10 de maio")
    assert found
    assert any(m["status"] == "pendente" for m in found)


def test_memoria_simples_entra_ativa_e_e_buscavel():
    state = {"memories": []}
    add_memories(state, extract_memories("eu gosto de anime"))
    found = relevant_memories(state, "pessoal", "anime")
    assert found[0]["text"] == "anime"
    assert found[0]["status"] == "ativa"


def test_correcao_de_nome_e_gosto():
    state = {"memories": []}
    add_memories(state, extract_memories("meu nome é Maria e eu gosto de café"))
    changes = process_corrections(
        state, "na verdade meu nome é Joana, não gosto mais de café", "pessoal"
    )
    assert changes
    texts = [m["text"] for m in state["memories"]]
    assert "Joana" in texts
    assert "Maria" not in texts
    assert "café" not in texts


def test_estado_da_relacao_evolui():
    state = {}
    rel = update_relationship(state, "companhia", "obrigada, amor, estava com saudade")
    assert rel["interactions"] == 1
    assert rel["affection"] > 10
    assert rel["mood"] == "carinhosa"


def test_resumo_local_da_conversa():
    summary = summarize_conversation(
        [
            {"role": "user", "content": "hoje fui à academia"},
            {"role": "assistant", "content": "que bom"},
            {"role": "user", "content": "depois vou viajar"},
        ]
    )
    assert "academia" in summary
    assert "viajar" in summary
