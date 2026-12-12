import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))

from freya.vault import Vault, VaultError


def test_cofre_criptografado_abre_com_senha(tmp_path):
    path = tmp_path / "cofre.freya"
    Vault.create(path, "senha-forte-123", {"profile": {"companion_name": "Luna"}})
    raw = path.read_text(encoding="utf-8")
    assert "Luna" not in raw
    vault = Vault.open(path, "senha-forte-123")
    assert vault.state["profile"]["companion_name"] == "Luna"


def test_cofre_recusa_senha_errada(tmp_path):
    path = tmp_path / "cofre.freya"
    Vault.create(path, "senha-forte-123", {"ok": True})
    with pytest.raises(VaultError):
        Vault.open(path, "senha-errada-123")
