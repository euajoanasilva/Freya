"""Inicia o bot Telegram da Freya.

Uso:
  FREYA_TELEGRAM_TOKEN=... FREYA_VAULT_PASSWORD=... python telegram/run_telegram.py
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))

from freya.telegram_bot import TelegramBot
from freya.vault import Vault

if __name__ == "__main__":
    data_dir = Path(os.environ.get("FREYA_DATA_DIR", "data")).resolve()
    username = os.environ.get("FREYA_USERNAME", "principal")
    vault_path = (
        data_dir / "cofre.freya"
        if username == "principal"
        else data_dir / "users" / f"{username}.freya"
    )
    password = os.environ.get("FREYA_VAULT_PASSWORD", "")
    if not password:
        raise SystemExit("Defina FREYA_VAULT_PASSWORD com a senha do cofre.")
    vault = Vault.open(vault_path, password)
    print("Bot Telegram da Freya rodando. Ctrl+C para parar.")
    TelegramBot(vault).poll_forever()
