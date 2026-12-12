"""Cofre pessoal criptografado da Freya.

O cofre é um arquivo JSON com envelope criptografado. A senha do usuário
deriva a chave com scrypt e o conteúdo é cifrado com AES-256-GCM.
Sem a senha, o conteúdo não pode ser lido — nem pelo servidor.
"""

from __future__ import annotations

import base64
import json
import os
import secrets
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

VAULT_VERSION = 1
_SCRYPT_N = 2**15
_SCRYPT_R = 8
_SCRYPT_P = 1


class VaultError(Exception):
    """Erro ao criar, abrir ou salvar o cofre."""


def _b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _b64d(data: str) -> bytes:
    return base64.b64decode(data.encode("ascii"))


def _derive_key(password: str, salt: bytes) -> bytes:
    kdf = Scrypt(salt=salt, length=32, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P)
    return kdf.derive(password.encode("utf-8"))


class Vault:
    """Um cofre pessoal: estado em memória + arquivo criptografado."""

    def __init__(self, path: Path, password: str, state: dict[str, Any]):
        self.path = path
        self._password = password
        self.state = state

    @classmethod
    def exists(cls, path: Path) -> bool:
        return path.is_file()

    @classmethod
    def create(cls, path: Path, password: str, state: dict[str, Any]) -> "Vault":
        if len(password) < 8:
            raise VaultError("A senha do cofre precisa ter pelo menos 8 caracteres.")
        if path.exists():
            raise VaultError("Já existe um cofre neste local.")
        vault = cls(path, password, state)
        vault.save()
        return vault

    @classmethod
    def open(cls, path: Path, password: str) -> "Vault":
        try:
            envelope = json.loads(path.read_text(encoding="utf-8"))
            salt = _b64d(envelope["salt"])
            nonce = _b64d(envelope["nonce"])
            ciphertext = _b64d(envelope["ciphertext"])
        except (OSError, ValueError, KeyError) as exc:
            raise VaultError("Arquivo de cofre inválido ou corrompido.") from exc
        key = _derive_key(password, salt)
        try:
            plaintext = AESGCM(key).decrypt(nonce, ciphertext, None)
        except InvalidTag as exc:
            raise VaultError("Senha incorreta.") from exc
        state = json.loads(plaintext.decode("utf-8"))
        return cls(path, password, state)

    def save(self) -> None:
        salt = secrets.token_bytes(16)
        nonce = secrets.token_bytes(12)
        key = _derive_key(self._password, salt)
        plaintext = json.dumps(self.state, ensure_ascii=False).encode("utf-8")
        ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)
        envelope = {
            "app": "Freya",
            "version": VAULT_VERSION,
            "kdf": "scrypt",
            "cipher": "AES-256-GCM",
            "salt": _b64e(salt),
            "nonce": _b64e(nonce),
            "ciphertext": _b64e(ciphertext),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)
