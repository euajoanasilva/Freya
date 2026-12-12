# Freya — Plano completo

Este documento define o que a Freya é, como ela vai funcionar, como será construída e em que ordem. Ele é a referência principal do projeto. Mudanças de direção devem ser registradas aqui antes de virarem código.

## 1. O que é a Freya

Freya é uma **plataforma pessoal de companhia virtual**, inspirada nas boas ideias do projeto Eron.IA, mas refeita do zero, de forma organizada e profissional.

- **Freya** é o nome do projeto, inspirado na deusa do amor da mitologia nórdica.
- A companhia criada dentro da plataforma é personalizável: nome, gênero, pronomes, personalidade, voz, avatar, tipo de relação, limites e forma de interagir.
- Pode ser namorada virtual, namorado virtual, companheira, companheiro, amiga, amigo ou assistente — quem decide é o usuário.
- Não é um produto para venda. É um projeto pessoal e gratuito: quem quiser baixa no GitHub, instala no próprio computador ou servidor e usa do seu jeito.
- Cada instalação é independente. Não existe servidor central, conta obrigatória ou nuvem da Freya.

## 2. Princípios inegociáveis

1. **A memória pertence ao usuário.** Memórias, preferências, perfil e evolução da relação ficam no PC ou servidor dele e só mudam de lugar se ele copiar/exportar.
2. **Nada pessoal é compartilhado.** Nem com outros usuários, nem com desenvolvedores, nem para treinamento coletivo.
3. **Conhecimento geral pode ser compartilhado.** Pesquisas e aprendizados sem nada pessoal podem entrar na biblioteca compartilhada de um servidor multiusuário.
4. **O usuário escolhe onde o motor mora.** Computador de casa, servidor próprio ou híbrido.
5. **O usuário escolhe o modelo.** Local, nuvem ou híbrido, com aviso claro do que sai da máquina em cada opção.
6. **O usuário escolhe o acesso à internet.** Nunca, só quando pedir ou quando precisar pesquisar.
7. **Tudo é personalizável desde a instalação.** Configuração guiada do zero, sem nada imposto.
8. **A identidade não depende do modelo.** Personalidade, memória e relação sobrevivem à troca do modelo de IA.
9. **A companhia não finge ser humana de verdade.** Emoções são simuladas e a natureza artificial nunca é escondida quando perguntada diretamente.
10. **Ações no mundo real exigem aprovação.** Enviar mensagem, publicar, comprar, apagar ou alterar arquivos sempre passa pelo usuário.

## 3. Como a pessoa usa

### 3.1 Instalação e primeira configuração

1. A pessoa baixa a Freya no GitHub (instalador Windows ou Docker para servidor).
2. Um assistente guiado pergunta, em linguagem simples:
   - Onde o motor vai ficar: casa, servidor ou híbrido
   - Qual modelo usar: local, nuvem ou híbrido
   - Nome, gênero, pronomes, personalidade, voz e avatar da companhia
   - Tipo de relação: amizade, namoro adulto, companhia ou assistência
   - Intensidade do carinho, limites e assuntos proibidos
   - O que a companhia pode lembrar e o que deve esquecer
   - Se ela pode mandar mensagens sozinha, e em quais horários
   - Acesso à internet: nunca, só quando pedir ou quando precisar
   - Senha do cofre pessoal
3. A companhia nasce com a identidade criada e começa a conversar.

### 3.2 Uso no dia a dia

- **Navegador no PC:** conversa, configuração completa, tela de memórias, biblioteca de conhecimento, backups.
- **Telegram no celular:** conversa rápida, mensagens de voz, fotos e mensagens espontâneas dentro dos horários permitidos.
- **Aplicativo Windows:** instala e gerencia o motor, abre a interface, fica na bandeja do sistema, inicia com o Windows, faz backup e atualização.

Exemplo de um dia: de manhã a companhia lembra dos compromissos; durante o dia ajuda numa pesquisa ou tarefa; à noite conversa lembrando do que aconteceu, das preferências e dos momentos importantes. A pessoa pode abrir a tela de memórias e corrigir ou apagar qualquer coisa.

### 3.3 Modos de relação

Os modos são separados de propósito, com memórias e regras próprias:

- **Companhia:** conversa, desabafo, humor, carinho, memória afetiva e mensagens espontâneas controladas.
- **Assistente:** pesquisa na internet, lembretes, agenda, e-mail, arquivos e tarefas com aprovação.
- **Íntimo adulto:** opcional, só para maiores de idade, com consentimento, intensidade escolhida pelo usuário e memória íntima isolada dos outros modos.

## 4. Arquitetura geral

```text
┌────────────────┐  ┌────────────────┐  ┌────────────────┐
│  Navegador PC  │  │    Telegram    │  │  App Windows   │
│   (web/PWA)    │  │   (celular)    │  │  (gerencia o   │
└───────┬────────┘  └───────┬────────┘  │     motor)     │
        │                   │           └───────┬────────┘
        └───────────────────┼───────────────────┘
                            │
                   ┌────────▼────────┐
                   │   FREYA CORE    │
                   │  motor central  │
                   ├─────────────────┤
                   │ Personalidade   │
                   │ Relação/emoções │
                   │ Memória pessoal │
                   │ Biblioteca geral│
                   │ Roteador de IA  │
                   │ Internet/ferram.│
                   │ Segurança       │
                   └────────┬────────┘
                            │
          ┌─────────────────┼─────────────────┐
          │                 │                 │
   ┌──────▼──────┐  ┌───────▼───────┐  ┌──────▼──────┐
   │ Modelo local│  │ Modelo nuvem  │  │  Internet   │
   │ LM Studio / │  │  (opcional,   │  │  (opcional, │
   │ Ollama etc. │  │   autorizado) │  │  autorizado)│
   └─────────────┘  └───────────────┘  └─────────────┘
```

Todas as interfaces conversam com o mesmo Core. É isso que garante uma única companhia, com uma única memória, em todos os lugares.

Detalhes técnicos em [ARQUITETURA.md](ARQUITETURA.md). Regras de dados em [PRIVACIDADE_E_MEMORIA.md](PRIVACIDADE_E_MEMORIA.md).

## 5. Onde o motor mora

| Opção | Vantagens | Limites |
|---|---|---|
| Computador de casa | Privacidade máxima, sem custo de servidor | PC precisa estar ligado para responder no Telegram |
| Servidor próprio | Disponível 24 horas para o celular | Custo mensal e responsabilidade pela segurança |
| Híbrido | Memórias em casa, modelo forte na nuvem quando autorizado | Texto enviado ao modelo de nuvem passa pelo provedor |

Acesso remoto ao motor de casa deve ser feito por conexão segura (VPN pessoal, Tailscale ou túnel reverso), nunca abrindo porta direto na internet sem proteção.

## 6. O cérebro: modelos intercambiáveis

A Freya não é um modelo de IA. Ela é a **identidade, a memória, a relação e as regras** que usam modelos existentes como cérebro.

- Adaptador compatível com API estilo OpenAI para modelos locais (LM Studio, Ollama, llama.cpp) e serviços de nuvem.
- Roteador de modelos: conversa íntima e memória pessoal preferem modelo local; tarefas difíceis podem ir para a nuvem, se o usuário autorizar.
- Cada provedor mostra um selo de privacidade: o que sai da máquina, para onde vai e o que o provedor pode guardar.
- Se o modelo cair, a Freya avisa e oferece alternativa; a memória nunca se perde por troca de modelo.
- Modelos menores e quantizados são o padrão local para não consumir memória RAM demais. O instalador recomenda o tamanho certo para o computador da pessoa.

## 7. Como ela aprende

Aprendizado principal é **memória organizada**, não retreinamento contínuo:

1. **Memória episódica** — momentos, conversas importantes e acontecimentos, com data.
2. **Memória pessoal semântica** — fatos sobre o usuário, preferências, regras e limites.
3. **Estado da relação** — intimidade, confiança, humor simulado, apelidos, piadas internas e evolução do vínculo.
4. **Correções e feedback** — quando o usuário corrige, a correção vira regra e substitui o erro.
5. **Resumos** — conversas longas viram resumos pesquisáveis; o histórico bruto é opcional.
6. **Pesquisa com fonte** — informação da internet só vira conhecimento salvo com fonte, data e verificação.
7. **Biblioteca compartilhada** — conhecimento geral, sem nada pessoal, pode ser compartilhado entre usuários do mesmo servidor.

Regras de aprendizado:

- Nada sensível é salvo sem o usuário poder ver, corrigir e apagar.
- Memória nova importante pode passar por uma fila de revisão: "quer que eu lembre disso?"
- Informação com prazo de validade (preço, notícia, agenda) expira ou é marcada como antiga.
- Conflito entre memórias: a mais recente e confirmada vence, e a antiga fica registrada como substituída.
- Ajuste fino (LoRA) é opcional e tardio, só com exemplos revisados e consentidos, para ensinar estilo — nunca como memória principal de fatos.

## 8. Internet e ferramentas

- Pesquisa web por provedores configuráveis, incluindo opção auto-hospedada (SearXNG) para privacidade.
- Leitura de páginas com extração de texto, citação de fontes e data da informação.
- Defesa contra instrução escondida em página: conteúdo da internet é dado, nunca ordem. Nada encontrado na web autoriza ação, envio de dados ou mudança de regra.
- Ferramentas de assistente entram em fases: lembretes, agenda, e-mail, arquivos e GitHub, sempre com aprovação para ações que mudam algo fora da conversa.
- Cada ferramenta tem permissão própria, que o usuário liga e desliga.

## 9. Voz e avatar

- Entrada por voz: reconhecimento local (Whisper) ou nuvem, à escolha do usuário.
- Saída por voz: síntese local ou nuvem, com voz escolhida na personalização.
- Telegram aceita e responde mensagens de voz.
- Avatar começa como imagem personalizável; animação (expressões, Live2D) é fase posterior e opcional.

## 10. Segurança

- Cofre pessoal criptografado com senha do usuário; sem senha, nem o servidor lê o conteúdo guardado.
- Login com senha forte e segundo fator opcional; sessões com expiração.
- Segredos (chaves de API, tokens) fora do cofre exportável, guardados no cofre de senhas do sistema operacional ou variáveis de ambiente.
- Backup exportável criptografado, com restauração testada.
- Registro de auditoria local: o que foi acessado, pesquisado, compartilhado e alterado.
- Atualizações assinadas com soma de verificação; o app Windows avisa e só atualiza com aprovação.
- Testes automáticos de isolamento: um usuário nunca pode ler dado de outro, nem por erro de interface.

Limites honestos de privacidade, avisados na configuração:

- Modelo de nuvem recebe o texto enviado para gerar a resposta.
- Telegram processa as mensagens que passam por ele; conversa pelo Telegram é conveniência, não privacidade máxima.
- Servidor de terceiros exige confiança no provedor; casa ou servidor próprio são as opções mais privadas.
- Privacidade máxima = motor em casa + modelo local + navegador/Windows.

## 11. Modo íntimo adulto

- Opcional e desligado por padrão.
- Só para usuários adultos, com confirmação de maioridade na ativação.
- Consentimento e limites configuráveis: intensidade, temas permitidos e proibidos, palavra de pausa.
- Memória íntima isolada: não aparece nos modos companhia/assistente nem na biblioteca compartilhada.
- Compatível com as regras do modelo escolhido; quem quiser liberdade total usa modelo local dentro da lei.
- Nunca envolve menores, nem em ficção, nem em brincadeira. Sem exceção.

## 12. Tecnologia escolhida

| Parte | Escolha | Motivo |
|---|---|---|
| Freya Core | Python 3.12 + FastAPI | Ecossistema de IA, fácil de manter e contribuir |
| Banco pessoal | SQLite dentro do cofre criptografado | Arquivo único, portátil, sem servidor de banco |
| Biblioteca compartilhada | SQLite ou PostgreSQL | SQLite em casa; PostgreSQL em servidor multiusuário |
| Busca de memória | Texto completo (FTS5) + vetores locais opcionais | Funciona sem modelo de embedding; melhora com ele |
| Interface web | React + TypeScript + Vite (PWA) | Responsiva, instalável, mesma base do app Windows |
| App Windows | Tauri | Leve, bandeja do sistema, instalador e atualização |
| Telegram | Bot oficial, polling em casa e webhook em servidor | Funciona nos dois modos de instalação |
| Servidor | Docker Compose + proxy HTTPS (Caddy) | Instalação simples e repetível |
| Criptografia | Argon2id + XChaCha20-Poly1305 | Padrão moderno para cofre com senha |

## 13. Estrutura do repositório

```text
Freya/
├── README.md
├── docs/
│   ├── PLANO_COMPLETO.md
│   ├── ARQUITETURA.md
│   ├── PRIVACIDADE_E_MEMORIA.md
│   └── ROADMAP.md
├── core/          # Freya Core (Python/FastAPI)
├── web/           # Interface web/PWA (React/TypeScript)
├── windows/       # Aplicativo Windows (Tauri)
├── telegram/      # Adaptador do Telegram
├── deploy/        # Docker Compose, instalador, scripts
└── tests/         # Testes de privacidade, memória e integração
```

## 14. Fases de construção

Resumo; detalhes e critérios de pronto em [ROADMAP.md](ROADMAP.md).

1. **Fundação** — Core, cofre pessoal, configuração guiada, conversa no navegador com modelo local ou nuvem.
2. **Memória viva** — memória episódica e pessoal, tela de memórias, correções, resumos e exportar/importar cofre.
3. **Telegram** — pareamento seguro, conversa, voz e mensagens espontâneas controladas.
4. **Windows** — instalador, bandeja, iniciar com o Windows, backup e atualização.
5. **Internet e biblioteca** — pesquisa com fontes, biblioteca compartilhada e regras de compartilhamento seguro.
6. **Voz e avatar** — falar e ouvir em todas as interfaces, avatar personalizável.
7. **Assistente** — lembretes, agenda, e-mail, arquivos e GitHub com aprovação.
8. **Polimento** — multiusuário completo, temas, acessibilidade, documentação de instalação e primeira versão pública.

## 15. O que a Freya não é

- Não é produto para venda, assinatura ou serviço central.
- Não coleta dados para desenvolvedores nem treina modelo com conversa de ninguém.
- Não promete consciência, sentimentos reais ou substituição de relação humana, terapia ou atendimento médico.
- Não age no mundo real sem aprovação do usuário.
- Não compartilha memória pessoal em nenhuma hipótese.

## 16. Decisões em aberto

- Licença do código (o projeto é gratuito e pessoal; a licença define o que outras pessoas podem fazer com o código).
- Nome do arquivo de cofre exportável (proposta: `.freya`).
- Provedor de pesquisa padrão para quem não auto-hospedar.
- Identidade visual: logo, cores e tema inspirados na Freya nórdica.
