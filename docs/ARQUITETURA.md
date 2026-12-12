# Freya — Arquitetura

## Visão geral

A Freya é uma plataforma integrada com um único motor central, o **Freya Core**. Navegador, Telegram e aplicativo Windows são apenas interfaces: todas conversam com o mesmo Core, que guarda a identidade da companhia, a memória e as regras.

```text
Navegador PC ─┐
Telegram ─────┼─► Freya Core ─► Modelo local / nuvem
App Windows ──┘        │
                       ├─► Cofre pessoal (criptografado)
                       ├─► Biblioteca compartilhada
                       └─► Internet / ferramentas (opcional)
```

## Componentes do Core

| Componente | Responsabilidade |
|---|---|
| Identidade | Nome, gênero, pronomes, personalidade, voz, avatar e limites da companhia |
| Relação | Estado do vínculo, emoções simuladas, intimidade, humor e evolução |
| Memória pessoal | Memórias episódicas, fatos, preferências, regras, correções e resumos |
| Biblioteca geral | Conhecimento pesquisado e verificado, compartilhável sem dados pessoais |
| Roteador de IA | Escolhe modelo local/nuvem/híbrido conforme tarefa, custo e privacidade |
| Pesquisa | Busca e leitura na internet com fontes, datas e defesa contra instrução escondida |
| Ferramentas | Lembretes, agenda, e-mail, arquivos e GitHub, com aprovação do usuário |
| Proatividade | Mensagens espontâneas dentro de horários, frequência e temas permitidos |
| Segurança | Login, sessões, cofre, permissões, auditoria e backups |

## Interfaces

- **Web/PWA (React + TypeScript):** conversa, configuração guiada, personalização, tela de memórias, biblioteca, usuários e backups. Responsiva para PC e celular.
- **Telegram:** bot oficial com pareamento por código e lista de usuários permitidos. Em casa usa long polling; em servidor usa webhook HTTPS. Aceita texto, voz e fotos.
- **Windows (Tauri):** instala e gerencia o Core como serviço local, bandeja do sistema, iniciar com o Windows, abrir a interface, backup, atualização e diagnóstico.

## Modelos de IA

- Adaptador principal compatível com API estilo OpenAI: LM Studio, Ollama, llama.cpp e serviços de nuvem.
- Roteamento por tarefa e privacidade: íntimo/pessoal prefere local; difícil pode ir para nuvem autorizada.
- Selo de privacidade por provedor e registro do que foi enviado.
- Troca de modelo não altera identidade nem memória.

## Dados

- **Cofre pessoal:** banco SQLite criptografado por usuário (Argon2id + XChaCha20-Poly1305), exportável em arquivo `.freya` com manifesto, versão e soma de verificação.
- **Biblioteca compartilhada:** SQLite em instalação doméstica; PostgreSQL em servidor multiusuário.
- **Segredos:** chaves e tokens fora do cofre exportável, no cofre do sistema operacional ou variáveis de ambiente.
- **Busca:** texto completo (FTS5) sempre; vetores locais opcionais para memória semântica.

## Instalação

- **Casa/Windows:** instalador com Core empacotado, dados na pasta do usuário, acesso local e remoto seguro opcional (VPN/Tailscale/túnel).
- **Servidor:** Docker Compose com Core, interface web, proxy HTTPS (Caddy), volumes de dados e backup agendado.
- **Atualização:** versões assinadas com soma de verificação; migração de banco com backup automático antes.

## Segurança da aplicação

- Senha forte, segundo fator opcional, sessões com expiração e limite de tentativas.
- Proteção CSRF, cabeçalhos de segurança e política de conteúdo na interface web.
- Permissão separada por ferramenta e por modo de relação.
- Auditoria local de acessos, pesquisas, compartilhamentos e alterações.
- Testes automáticos de isolamento entre usuários e de restauração de backup.
