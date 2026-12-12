# Freya — Instalação

## No computador de casa

Requer Python 3.11 ou mais novo.

```bash
git clone https://github.com/euajoanasilva/Freya.git
cd Freya
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python core/run.py
```

Abra `http://127.0.0.1:8765`, crie a senha do cofre e personalize sua companhia.

Para conversas completas, carregue um modelo no LM Studio ou Ollama e escolha o provedor compatível na configuração. Sem modelo, ela responde em modo demonstração.

## No servidor próprio

```bash
cd deploy
docker compose up -d --build
```

Troque o domínio no `Caddyfile` para HTTPS automático. Sem domínio, não exponha a porta na internet: acesse por VPN pessoal ou túnel seguro.

## Telegram

Veja [telegram/README.md](../telegram/README.md).

## Windows

Veja [windows/README.md](../windows/README.md).

## Variáveis de ambiente opcionais

| Variável | Uso |
|---|---|
| `FREYA_DATA_DIR` | Pasta dos cofres e da biblioteca compartilhada |
| `FREYA_HOST` / `FREYA_PORT` | Endereço e porta do Core |
| `FREYA_MODEL_API_KEY` | Chave do modelo de nuvem, se usar |
| `FREYA_TELEGRAM_TOKEN` | Token do bot do Telegram |
| `FREYA_VAULT_PASSWORD` | Senha do cofre para o bot Telegram |
| `FREYA_SEARXNG_URL` | Pesquisa auto-hospedada |
| `FREYA_BRAVE_API_KEY` | Pesquisa Brave, se usar |
| `FREYA_VOICE_BASE_URL` / `FREYA_VOICE_API_KEY` | Voz (reconhecimento e síntese) |
| `FREYA_GITHUB_TOKEN` | Integração GitHub do assistente |

Segredos ficam em variáveis de ambiente, nunca dentro do cofre exportável.
