<p align="center">🌐 <a href="README.md">English</a> · <b>Português (Brasil)</b></p>

<div align="center">

# 🧭 Engineering Workflow

**Comece qualquer projeto com um fluxo de trabalho para agentes de IA que já funciona — com Claude Code, opencode ou Codex, ou sem IA nenhuma.**

Modelos (templates), regras e um sandbox de desenvolvimento em Docker pronto.
Aponte seu agente de IA para esta biblioteca e ele configura o seu projeto:
branches, testes, pull requests, CI, releases e um sandbox que você liga com
um comando, no Windows, no macOS ou no Linux.

[![Licença: Proprietária](https://img.shields.io/badge/license-Proprietary-red)](#-licença)
[![Templates](https://img.shields.io/badge/templates-100%2B-8250df)](templates/)
[![Plataformas](https://img.shields.io/badge/platforms-Linux%20%7C%20macOS%20%7C%20WSL2%20%7C%20Windows-4c8bf5)](#-antes-de-começar)
[![Validado](https://img.shields.io/badge/validated-%60make%20check%60-22c55e)](#-trabalhando-nesta-biblioteca)

</div>

## 📑 Sumário

- [✨ O que você ganha](#-o-que-você-ganha)
- [✅ Antes de começar](#-antes-de-começar)
- [🚀 Configurar um projeto](#-configurar-um-projeto)
- [🛠️ O dia a dia no seu projeto](#️-o-dia-a-dia-no-seu-projeto)
- [⬆️ Mantenha tudo atualizado](#️-mantenha-tudo-atualizado)
- [🩺 Solução de problemas](#-solução-de-problemas)
- [⚙️ Como funciona](#️-como-funciona)
- [📚 Referência](#-referência)
- [🔧 Trabalhando nesta biblioteca](#-trabalhando-nesta-biblioteca)
- [🤝 Como contribuir](#-como-contribuir)
- [📄 Licença](#-licença)

## ✨ O que você ganha

- **Um comando para começar.** `make start` verifica o Docker, cria o seu
  `.env`, constrói a imagem se precisar, liga o sandbox em segundo plano e
  diz o que rodar em seguida.
- **Agentes de IA já instalados.** Claude Code, opencode e Codex ficam dentro
  da imagem Docker do projeto. `make claude-auto` (ou `opencode-auto`,
  `codex-auto`) abre um deles dentro do container, não no seu computador.
- **Ou programe na mão.** `make shell` abre um terminal dentro do mesmo
  sandbox, com todas as ferramentas do projeto. Nada exige IA.
- **Login uma vez só.** Cada agente pede login na primeira vez e guarda num
  volume do Docker. Reiniciar ou reconstruir não desloga você.
- **Atualização com um comando.** `make agents-upgrade` leva todos os agentes
  para a última versão e mantém os logins.
- **Windows, macOS e Linux.** Os mesmos nomes de comando funcionam em todo
  lugar. No Windows sem WSL2, rode-os com `python scripts/dev-up.py`.
- **Um conjunto de regras para todos os agentes.** `AGENTS.md` e três
  arquivos de instruções (workflow, testes, memória) dizem a qualquer agente
  como trabalhar: issue → branch → pull request → merge, testes antes do
  merge, nenhum segredo em commit.
- **Seus segredos ficam escondidos.** Dentro do sandbox, o `.env` é um arquivo
  vazio e somente leitura para todos os agentes, e o sandbox se recusa a
  ligar enquanto houver outro arquivo de segredos no projeto.
- **Ferramentas de release** para projetos que entregam um programa: pacotes
  para todas as plataformas, checksums, ícones no Windows e um GitHub Release
  verificado.

## ✅ Antes de começar

Você precisa de três coisas. A tabela mostra como conseguir cada uma no seu
sistema.

| Você precisa de | Linux | macOS | Windows |
|---|---|---|---|
| **Docker**, rodando | [Docker Engine](https://docs.docker.com/engine/install/) + plugin Compose | [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/) | [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) com o backend WSL2 |
| **Git** | o gerenciador de pacotes do sistema | `xcode-select --install` | [Git for Windows](https://git-scm.com/download/win), ou o Git dentro do WSL2 |
| **make** | geralmente já vem (`sudo apt install make`) | `xcode-select --install` | dentro do WSL2 (recomendado), **ou** Python 3.10+ para usar `scripts/dev-up.py` |

Para usar IA, você também precisa de uma conta ou chave de API de pelo menos
um agente: [Claude Code](https://claude.com/claude-code),
[opencode](https://opencode.ai) ou [Codex](https://developers.openai.com/codex).
Você não instala os agentes: eles já vêm dentro do sandbox.

> [!TIP]
> **No Windows, use o WSL2 se puder.** Instale com `wsl --install` num
> PowerShell de administrador, abra o Ubuntu e trabalhe na sua pasta home do
> Linux (`~/`), não em `/mnt/c`. Assim todo comando `make` funciona como no
> Linux, e as mudanças de arquivo ficam muito mais rápidas.

No Linux, entre no grupo `docker` uma vez, para usar o Docker sem `sudo`:
`sudo usermod -aG docker "$USER"`, depois saia e entre de novo na sessão.

## 🚀 Configurar um projeto

Funciona para projeto **novo** e para projeto **que já existe**. O agente lê
o que já está lá e só adiciona o que falta.

**1. Baixe esta biblioteca** ao lado do seu projeto:

```bash
git clone https://github.com/<owner>/engineering-workflow.git
```

**2. Descreva o seu projeto.** Copie o modelo de contexto para o seu projeto
e preencha: nome, o que ele faz, a linguagem e os comandos. Respostas curtas
bastam.

```bash
cp engineering-workflow/templates/PROJECT_CONTEXT.md.template meu-projeto/PROJECT_CONTEXT.md
```

**3. Peça ao seu agente para configurar.** Abra o agente na pasta do seu
projeto (no seu computador, só neste primeiro passo) e diga:

> *"Leia `../engineering-workflow/WORKFLOW_PROMPT.md` e use para configurar
> este projeto. Os modelos estão em `../engineering-workflow/templates/`."*

O agente preenche o `AGENTS.md`, o Makefile, o sandbox Docker, o CI e as
configurações do GitHub, trocando cada placeholder pelos valores do seu
projeto. Para um repositório vazio, acrescente *"só prepare o repositório"*:
ele faz a configuração, não escreve código da aplicação e para no primeiro
pull request.

**4. Ligue o sandbox:**

```bash
cd meu-projeto
make start
```

A partir daqui você trabalha dentro do sandbox. Veja a próxima seção.

<details>
<summary>Sem agente de IA? Configure na mão</summary>

Copie os modelos que precisar e troque cada `<placeholder>`:

```bash
cp engineering-workflow/templates/AGENTS.md.template          meu-projeto/AGENTS.md
cp engineering-workflow/templates/Makefile.template           meu-projeto/Makefile
cp engineering-workflow/templates/Dockerfile.template         meu-projeto/Dockerfile
cp engineering-workflow/templates/docker-compose.yml.template meu-projeto/docker-compose.yml
```

Copie um arquivo por vez e tire o sufixo `.template`; não copie a pasta
inteira. A [tabela de placeholders](#-referência) diz o que colocar em cada um.

</details>

## 🛠️ O dia a dia no seu projeto

Estes comandos funcionam em todo projeto configurado com esta biblioteca.

| Eu quero… | Linux, macOS, WSL2 | Windows sem WSL2 |
|---|---|---|
| **começar** (primeira vez e todo dia) | `make start` | `python scripts/dev-up.py start` |
| trabalhar com o Claude Code | `make claude-auto` | `python scripts/dev-up.py claude-auto` |
| trabalhar com o opencode | `make opencode-auto` | `python scripts/dev-up.py opencode-auto` |
| trabalhar com o Codex | `make codex-auto` | `python scripts/dev-up.py codex-auto` |
| programar na mão (terminal dentro) | `make shell` | `python scripts/dev-up.py shell` |
| acompanhar os logs | `make logs` | `python scripts/dev-up.py logs` |
| conferir se está tudo bem | `make doctor` | `python scripts/dev-up.py doctor` |
| rodar os testes e verificações | `make check` | dentro do `shell`: `make check` |
| parar | `make stop` | `python scripts/dev-up.py stop` |
| ver todos os comandos | `make help` | `python scripts/dev-up.py help` |

**Auto ou não?** Os comandos `-auto` deixam o agente trabalhar sem pedir
permissão a cada ação. Isso é seguro o bastante porque ele roda **dentro do
container**: pode mudar a pasta do projeto, mas não o resto do seu
computador. Tire o `-auto` (`make claude`) para aprovar cada ação você mesmo.

| | Claude Code | opencode | Codex |
|---|---|---|---|
| sem perguntar | `make claude-auto` | `make opencode-auto` | `make codex-auto` |
| pergunta antes de cada ação | `make claude` | `make opencode` | `make codex` |
| proteção do `.env` | escondido no sandbox + lista de bloqueio | escondido no sandbox + lista de bloqueio | escondido no sandbox |

## ⬆️ Mantenha tudo atualizado

| Eu quero… | Rode |
|---|---|
| atualizar todos os agentes de IA para a última versão | `make agents-upgrade` |
| atualizar um agente | `make claude-upgrade` (ou `opencode-upgrade`, `codex-upgrade`) |
| ver versões, logins e versões mais novas dos agentes | `make agents-version` |
| aplicar uma mudança no Dockerfile | `make dev-build` (o `make start` avisa quando precisa) |
| levar um projeto para o fluxo mais novo | `git pull` nesta biblioteca, depois peça ao agente: *"Leia `../engineering-workflow/WORKFLOW_PROMPT.md` e atualize o fluxo deste projeto."* |

Os logins sobrevivem a atualizações e reconstruções. Só o `make reset`
desloga você: ele apaga os volumes do sandbox, inclusive os logins e
qualquer banco de dados local.

## 🩺 Solução de problemas

Rode `make doctor` primeiro. Ele confere o Docker, a imagem, o token do
GitHub, o sandbox e o login de cada agente, e diz o que fazer em cada caso.

**"Docker is installed but not running"**: abra o Docker Desktop e espere ele
dizer que está rodando. No Linux: `sudo systemctl start docker`.

**"permission denied" ao falar com o Docker (Linux)**: seu usuário não está
no grupo `docker`. Rode `sudo usermod -aG docker "$USER"`, depois saia e
entre de novo.

**"host port … is already in use"**: outro programa está usando a porta.
Ligue em outra: `HOST_PORT=8090 make start`.

**"the dev image is out of date"**: o Dockerfile mudou desde que a imagem foi
construída. Rode `make dev-build` e depois `make start`. Os logins ficam.

**`make` falha no Windows** (`'test' is not recognized`, `missing separator`):
o `make` precisa de um shell POSIX. Use o WSL2, ou o mesmo comando pelo
Python: `python scripts/dev-up.py start`. Se o PowerShell bloquear scripts,
rode `powershell -ExecutionPolicy Bypass -File .\scripts\dev-up.ps1 start`.

**`/bin/bash^M: bad interpreter` ou `$'\r': command not found`**: os scripts
vieram com finais de linha do Windows. Corrija o checkout uma vez:

```bash
git rm --cached -r . >/dev/null && git reset --hard
```

**O app não responde, ou o agente não acessa a internet**: `make stop` e
depois `make start`. Se continuar, rode `make doctor`.

**Começar do zero**: `make reset` (desloga todos os agentes) e depois
`make start`.

## ⚙️ Como funciona

```text
seu terminal ── make start / make claude-auto ──▶ docker compose ──▶ sandbox de dev (container Linux)
                                                                    ├─ /workspace   ← a pasta do seu projeto
                                                                    ├─ claude, opencode, codex  (versões fixas na imagem)
                                                                    └─ logins       ← volumes do Docker, um conjunto por projeto
```

- **As regras ficam no repositório.** O `AGENTS.md` é o manual do projeto. O
  Claude Code lê o `CLAUDE.md`, que importa o manual e os arquivos de
  instruções; o opencode carrega tudo pelo `opencode.json`; o Codex lê o
  `AGENTS.md`.
- **Os agentes ficam na imagem.** O `Dockerfile` fixa a versão de cada
  agente, então todo mundo no projeto usa a mesma, em qualquer sistema. Do
  seu computador só entram o projeto, sua configuração do git e seu login do
  GitHub CLI.
- **Os logins ficam em volumes.** Cada agente salva o próprio login num
  volume do Docker, então recriar ou reconstruir o container não perde nada.
  Nenhuma chave de API passa por arquivo de configuração.
- **A imagem sabe de onde veio.** Se você mudar o Dockerfile, o `make start`
  para e pede `make dev-build`, em vez de continuar usando a imagem velha sem
  avisar.
- **As proteções vêm em camadas.** O container é o muro de fora, por isso o
  modo auto pode pular as perguntas. Dentro dele, o `.env` fica escondido de
  todos os agentes. O CI roda nos pull requests de release, um "branch gate"
  confere os nomes das branches, e o `make check` falha alto em vez de
  reportar uma execução que não fez nada.

O `WORKFLOW_PROMPT.md` é o roteiro de 6 fases que o agente segue ao configurar
ou atualizar um projeto:

| Fase | O que acontece |
|-------|---------|
| **1. Inspecionar** | ler o projeto como ele está |
| **2. Configurar** | adicionar ou atualizar a configuração do projeto |
| **3. Identificar** | achar lacunas no fluxo |
| **4. Melhorar** | corrigir no lugar, cada mudança com um motivo |
| **5. Registrar** | anotar o que mudou e por quê |
| **6. Validar** | conferir que tudo funciona e que nenhum segredo vazou |

O agente **adapta** os arquivos em vez de copiar: os placeholders recebem
valores reais, as seções que não se aplicam são apagadas, e nada desta
biblioteca (histórico, números de issue) vai parar no seu projeto.

## 📚 Referência

A lista completa de modelos e a tabela de placeholders ficam no README em
inglês, para que exista uma só fonte e ela nunca fique desatualizada:

- [Todos os modelos e para que servem](README.md#-reference)
- [Todos os placeholders e o que colocar em cada um](README.md#-reference)

Regra para copiar: copie um arquivo `*.template` por vez e tire o sufixo.
Não use `cp -r templates/ ...`, porque isso leva arquivos gerados que o seu
projeto não deve ter.

## 🔧 Trabalhando nesta biblioteca

```bash
make check               # valida tudo (o mesmo que o CI roda)
make dev                 # opencode em modo auto neste repositório
make dev AGENT=claude    # ou AGENT=codex
make agents-version      # versões dos três agentes no seu computador
make agents-upgrade      # atualiza os que estiverem instalados
```

O `make check` roda o `scripts/validate.py` (só a biblioteca padrão do
Python), com mais de 80 verificações de regressão: configurações válidas,
modelos com seus placeholders, proteções de segredo que bloqueiam segredos de
verdade, sandbox que mantém logins, launcher e Makefile de acordo, e mais.
Cada verificação protege contra um erro que um projeto real cometeu, e todas
estão listadas no [AGENTS.md](AGENTS.md).

| Eu quero… | Leia |
|---|---|
| entender o fluxo completo e as regras dos agentes | [AGENTS.md](AGENTS.md) |
| rodar a metodologia | [WORKFLOW_PROMPT.md](WORKFLOW_PROMPT.md) |
| reportar um problema ou contribuir | [CONTRIBUTING.md](CONTRIBUTING.md) |

**O que esta biblioteca não faz:** ela não tem código de aplicação; o
`make check` valida o formato dos modelos, não o comportamento de um projeto
feito com eles; e uma mudança no workflow de release só está verificada
depois que uma execução com tag roda. Pulado não é aprovado.

## 🤝 Como contribuir

Issues, ideias e pull requests são bem-vindos. Veja o
[CONTRIBUTING.md](CONTRIBUTING.md) (em inglês). A exigência na revisão é a
mesma para código escrito por pessoas e por agentes: diga o que foi
verificado e o que não foi.

## 📄 Licença

Proprietária. Todos os direitos reservados.
