# CoreCraft — Bitcoin Coders

Repositório de atividades práticas do programa **CoreCraft**, parte da iniciativa [Bitcoin Coders](https://github.com/Bitcoin-Coders/bitcoin-coders) — uma formação técnica voltada para desenvolvedores que desejam entender, operar e construir sobre o protocolo Bitcoin.

> "Build. Verify. Contribute."

## Sobre o programa

O Bitcoin Coders é uma iniciativa educacional brasileira com foco em formação técnica profunda sobre Bitcoin. O programa CoreCraft é a trilha prática do curso, estruturada em mentorias progressivas onde cada atividade evolui o sistema construído na etapa anterior.

O objetivo central é ir além de exibir dados brutos do Bitcoin Core — cada atividade adiciona uma camada de **interpretação e inteligência** sobre as informações do node.

**Restrições de design adotadas no curso:**

- Sem ZMQ nas primeiras atividades (apenas RPC)
- Sem banco de dados
- Sem bibliotecas Bitcoin de terceiros (ex: bitcoinjs-lib)
- Toda a lógica baseada em RPC + processamento no backend

## Estrutura

```
corecraft/
├── atividade-1/   # Snapshot Inteligente: interpretando o estado via RPC
├── atividade-2/   # Processamento de eventos: ZMQ + estado derivado + deploy externo
├── atividade-3/   # Múltiplas wallets e interpretação de transações
└── README.md
```

Cada atividade contém sua própria pasta `backend/` (Python + Flask) e `frontend/` (HTML/JS puro), além de um `.env.example` com as variáveis necessárias.

---

## Atividade 1 — Snapshot Inteligente

**Tema:** Interpretando o estado do Bitcoin via RPC

O sistema consulta o Bitcoin Core via RPC e transforma os dados brutos em informação estruturada e interpretada. Em vez de apenas exibir o que o node retorna, o backend aplica lógica própria para classificar e resumir o estado atual.

**Endpoints implementados:**

| Endpoint | Descrição |
|---|---|
| `GET /api/mempool/summary` | Analisa a mempool: contagem de txs, tamanho total, fee média/min/max e distribuição por nível (low/medium/high) |
| `GET /api/blockchain/lag` | Avalia a sincronização do node: blocos validados, headers conhecidos e diferença entre eles |

**Frontend:** painel com dois cards — *Mempool Intelligence* e *Node Sync Status*.

**Stack:** Python, Flask, requests. Sem ZMQ, sem banco de dados.

---

## Atividade 2 — Processamento de Eventos

**Tema:** Camada orientada a eventos com ZMQ e deploy em ambiente externo

O sistema passa a observar eventos em tempo real através do ZMQ do Bitcoin Core. Uma thread dedicada escuta as notificações de novos blocos e transações, armazenando-as em buffers na memória. O backend expõe esses dados interpretados e compara o que foi observado via ZMQ com o estado atual via RPC.

A atividade também exige que o sistema seja executado fora do ambiente local — em uma VPS ou via túnel público (ex: Cloudflare Tunnel).

**Endpoints implementados:**

| Endpoint | Descrição |
|---|---|
| `GET /api/events/summary` | Resumo da atividade ZMQ: txs observadas, blocos, taxa de eventos (tx/s) e timestamp do último evento |
| `GET /api/events/latest` | Últimos blocos (hash + timestamp) e últimas transações (txid + timestamp) recebidos via ZMQ |
| `GET /api/events/state-comparison` | Compara o último bloco visto via ZMQ com o `getbestblockhash` via RPC, indicando divergência |

**Frontend:** cards *Event Activity* e *Últimos Eventos*, com alerta visual de divergência entre ZMQ e RPC.

**Stack:** Python, Flask, pyzmq. Requer ZMQ habilitado no `bitcoin.conf`.

---

## Atividade 3 — Múltiplas Wallets e Transações Interpretadas

**Tema:** Suporte a múltiplas wallets e interpretação do ciclo de vida das transações

O sistema evolui para operar com múltiplas wallets do Bitcoin Core, separando explicitamente as chamadas RPC globais do node daquelas específicas de uma wallet (`/wallet/NOME`). Além disso, o backend passa a interpretar o estado de cada transação acompanhada, produzindo mensagens e alertas significativos para o usuário.

**Endpoints implementados:**

| Endpoint | Descrição |
|---|---|
| `GET /wallets` | Lista wallets disponíveis no node, wallets carregadas e wallet atualmente selecionada |
| `POST /wallet/select` | Seleciona (e carrega, se necessário) uma wallet como contexto ativo |
| `GET /wallet/status` | Retorna saldo e quantidade de UTXOs da wallet selecionada |
| `GET /tx/<txid>` | Consulta enriquecida de transação: status interpretado, tempo na mempool, confirmações e alertas |

**Frontend:** seletor de wallet, indicador de saldo/UTXOs, status interpretado das transações (`broadcast → mempool → confirmed`).

**Stack:** Python, Flask, requests. Requer Bitcoin Core com suporte a wallets nomeadas.

---

## Como executar cada atividade

```bash
# 1. Entre na pasta da atividade desejada
cd atividade-1   # ou atividade-2, atividade-3

# 2. Copie o arquivo de variáveis de ambiente e preencha com suas credenciais
cp .env.example .env

# 3. Instale as dependências
pip install -r backend/requirements.txt

# 4. Inicie o backend
cd backend
set -a && source ../.env && set +a
python3 app.py
```

O painel estará disponível em `http://localhost:5000`.

---

## Pré-requisitos

- Bitcoin Core em execução (signet recomendado para testes)
- RPC habilitado no `bitcoin.conf`
- Para a atividade 2: ZMQ habilitado (`zmqpubhashblock` e `zmqpubhashtx`)
- Python 3.10+
