# Freya

> Plataforma pessoal e privada de companhia virtual com memória, personalização e acesso opcional à internet.

**Freya** é o nome do projeto, inspirado na deusa do amor da mitologia nórdica. A companhia criada dentro dele é totalmente personalizável: nome, gênero, pronomes, personalidade, voz, avatar, tipo de relação, limites e forma de interagir.

O projeto não é um produto para venda. A ideia é ser um projeto pessoal e gratuito: quem quiser baixa no GitHub, instala no próprio computador ou servidor e usa do seu jeito.

## Ideia central

A Freya é uma plataforma integrada com um único motor central — o **Freya Core** — acessado por diferentes interfaces:

- **Navegador no PC** — conversa, configuração completa, personalização e controle das memórias
- **Telegram no celular** — conversa rápida, voz, fotos e mensagens espontâneas
- **Aplicativo Windows** — instala e gerencia o motor, abre a interface, inicia com o Windows, faz backup e atualização

Todas as interfaces usam a mesma companhia e a mesma memória. A pessoa pode começar uma conversa no PC, continuar no celular e voltar ao Windows sem perder contexto.

## Onde o motor fica

O usuário escolhe:

- **Computador de casa** — mais privado e sem custo de servidor; o PC precisa estar ligado para responder no Telegram
- **Servidor próprio** — disponível 24 horas para o celular; o usuário paga e cuida da segurança
- **Híbrido** — motor e memórias em casa, com modelo de nuvem apenas quando autorizado

## Privacidade

A memória pertence só ao usuário.

- Memórias, preferências, perfil e evolução da relação ficam no PC ou servidor do próprio usuário
- Não existe servidor central da Freya guardando memórias
- Não existe treinamento coletivo com conversas pessoais
- Os desenvolvedores não têm acesso nem chave mestra
- Cada usuário tem um **cofre pessoal** separado, protegido por senha
- O cofre pode ser exportado em arquivo e importado em outro computador ou servidor pelo próprio usuário
- Se várias pessoas usarem o mesmo servidor, os perfis pessoais continuam isolados
- Pesquisas e aprendizados gerais podem entrar numa **biblioteca compartilhada** do servidor, desde que não contenham nada pessoal

## Aprendizado

A companhia aprende principalmente por memória organizada, não por retreinar o modelo o tempo todo:

- Memórias pessoais e momentos importantes
- Preferências, regras e limites
- Correções e feedback do usuário
- Resumos de conversas e evolução da relação
- Pesquisas na internet com fonte e data, quando o usuário autorizar
- Biblioteca de conhecimento geral compartilhável, sem dados pessoais

O modelo de IA é intercambiável: local, nuvem ou híbrido. A identidade da companhia vem da personalidade, da memória, da relação e das regras — e continua a mesma se o modelo mudar.

## Acesso à internet

O usuário escolhe na configuração:

- **Nunca** — a companhia não acessa a internet
- **Só quando pedir** — pesquisa apenas sob comando
- **Quando precisar** — pesquisa automaticamente quando a pergunta exige informação atual

## Status

✅ **Versão 1.0 — todas as fases construídas:** Freya Core com cofre pessoal criptografado, configuração guiada, conversa no navegador e no Telegram, aplicativo Windows (Tauri), memória viva com revisão/correção/busca, estado da relação, resumos locais, importar/exportar cofre, pesquisa na internet com fontes, biblioteca compartilhada de conhecimento geral, multiusuário isolado, voz e avatar, assistente com lembretes/tarefas/aprovações, modo íntimo adulto opcional (18+) e travas de segurança.

## Como rodar

Requer Python 3.11 ou mais novo.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python core/run.py
```

Depois abra `http://127.0.0.1:8765` no navegador, crie a senha do cofre e personalize sua companhia.

Sem modelo configurado, ela responde em modo demonstração. Para conversas completas, carregue um modelo no LM Studio ou Ollama e escolha **LM Studio / Ollama / nuvem compatível** na configuração, informando endereço e nome do modelo. Chave de API de nuvem, se usar, vai na variável de ambiente `FREYA_MODEL_API_KEY` — nunca dentro do cofre.

## Documentação

- [Plano completo](docs/PLANO_COMPLETO.md)
- [Arquitetura](docs/ARQUITETURA.md)
- [Privacidade e memória](docs/PRIVACIDADE_E_MEMORIA.md)
- [Roteiro de construção](docs/ROADMAP.md)
- [Segurança e modo adulto](docs/SEGURANCA_E_MODO_ADULTO.md)
- [Instalação](docs/INSTALACAO.md)
- [Telegram](telegram/README.md)
- [Windows](windows/README.md)
