# 💌 BomplimentsAPI

Mini app full-stack em **Python 3.12 + Flask** que entrega elogios por API REST, site e bot Telegram. Nasceu como um projeto único e hoje é organizado como **monorepo**: o núcleo (`app/`) é reutilizável em qualquer outro projeto Python, a API web (`api/`) consome esse núcleo, e o bot (`bot/`) fala com a API por HTTP.

- Persistência: **SQLite** (`instance/elogios.db`, WAL) com 40 elogios iniciais categorizados.
- Front-end: HTML/CSS/JS vanilla, sem frameworks.
- Canal principal: **Telegram** (envio diário + comandos), com adaptadores para e-mail e Discord e WhatsApp documentado.
- Erros padronizados: `{"erro": "..."}`; mensagens e interface em **PT-BR**.
- Segredos: **nunca** no repositório — tudo por variáveis de ambiente (`.env` no `.gitignore`).

---

## 🏗️ Estrutura real do monorepo

```text
ApiElogios/
├── app/                       # núcleo reutilizável (Blueprint)
│   ├── __init__.py            # create_app(config_name, database_path, serve_web, legacy_routes)
│   ├── config.py              # Development / Testing / Production
│   ├── db.py                  # conexão SQLite (WAL), schema e criação de tabelas
│   ├── dados.py               # catálogo inicial (40 elogios) + seed idempotente
│   ├── repo.py                # funções puras de acesso a dados + validações
│   ├── erros.py               # handlers de erro em JSON
│   └── blueprints/
│       ├── elogios.py         # Blueprint "elogios" → /api/v1/elogios
│       └── saude.py           # GET /healthz
├── api/                       # app web + shims de compatibilidade
│   ├── app.py                 # create_app() e entrypoint de dev (python api/app.py)
│   ├── db.py, dados.py, repo.py  # re-exportam app.*
│   └── requirements.txt
├── bot/                       # integrações (consomem a API por HTTP)
│   ├── config.py              # leitura de .env
│   ├── client.py              # httpx.AsyncClient
│   ├── bot.py                 # comandos, curtidas, reação ❤️ e job diário
│   ├── persona.py             # personalização opcional com LLM + fallback
│   ├── adapters/              # base, telegram, email, discord, whatsapp
│   └── requirements.txt
├── templates/index.html       # interface web
├── static/css/style.css       # identidade visual roxa
├── static/js/script.js        # fetch, aleatório, copiar, favoritos, explorar
├── data/fatos.json            # fatos para a IA (não sensível, editar antes de usar)
├── tests/                     # pytest (API + bot)
├── scripts/backup_db.sh       # backup consistente do SQLite com rotação
├── wsgi.py                    # entrypoint WSGI (gunicorn)
├── Dockerfile, .dockerignore, docker-compose.yml
├── openapi.yaml               # contrato público v1
├── WHATSAPP.md                # notas sobre Cloud API oficial
├── .env.example               # modelo de configuração (copie para .env)
├── requirements.txt           # instala api/ + bot/
├── requirements-dev.txt       # pytest, pytest-cov, ruff
├── Makefile                   # make install / test / lint / run / bot
└── .github/workflows/tests.yml
```

---

## 🚀 Setup local

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
make install                       # ou: pip install -r requirements.txt -r requirements-dev.txt
make run                           # ou: make dev, ou: python3 api/app.py
```

> O `Makefile` usa `PYTHON ?= python3`, então funciona tanto com o venv ativado quanto sem ele (desde que as dependências estejam instaladas).

A API sobe em `http://127.0.0.1:5000` e o site em `http://127.0.0.1:5000/`.
Variáveis úteis: `PORT` (default `5000`), `DATABASE_PATH` (default `instance/elogios.db`), `FLASK_CONFIG` (`development` | `testing` | `production`).

> O banco é criado automaticamente na primeira inicialização, com as tabelas `elogios`, `enviados` e `curtidas` e o seed dos 40 elogios.

### Testes e lint

```bash
make test                          # pytest -q
make lint                          # ruff check .
pytest -q --cov=app --cov-fail-under=70
```

O GitHub Actions roda `ruff check .` e `pytest -q --cov=app --cov-fail-under=70` a cada push/PR.

---

## 📡 Endpoints

Contrato versionado em **`/api/v1/elogios`** (documentado em `openapi.yaml`). As rotas antigas (`/elogios`, `/curtidas`) continuam funcionando por compatibilidade, com header `Deprecation: true` e `Link: </api/v1/elogios>; rel="successor-version"`.

| Método | Rota | Descrição | Sucesso | Erro |
|---|---|---|---|---|
| `GET` | `/` | Interface web | `200 HTML` | — |
| `GET` | `/healthz` | Saúde e total de elogios | `200 {"status":"ok","total":40}` | — |
| `GET` | `/api/v1/elogios?pagina=1&limite=20&categoria=amor` | Lista paginada e filtrável | `200 {"total","pagina","limite","itens":[...]}` | `400` |
| `GET` | `/api/v1/elogios/<id>` | Busca por ID | `200` item | `404` |
| `GET` | `/api/v1/elogios/aleatorio?chat_id=web&canal=web` | Sorteia não enviado ao par `(chat_id, canal)` e registra em `enviados`; reinicia o ciclo quando todos foram enviados | `200` item | `404` |
| `POST` | `/api/v1/elogios` | Cria elogio `{"mensagem","categoria?"}` | `201` item | `400` / `409` |
| `PUT` | `/api/v1/elogios/<id>` | Atualiza `mensagem` e/ou `categoria` | `200` item | `400` / `404` / `409` |
| `DELETE` | `/api/v1/elogios/<id>` | Remove elogio | `200 {"removido": id}` | `404` |
| `POST` | `/api/v1/elogios/curtidas` | Registra curtida `{"elogio_id","chat_id?"}` | `201` | `400` / `404` |

Formato do item:

```json
{"id": 1, "mensagem": "Você é minha Princesa", "categoria": "amor", "created_at": "2026-12-26 08:00:00"}
```

Categorias aceitas: `amor`, `amizade`, `animo`, `trabalho`, `aparencia`, `familia`, `geral`.
Validações: `mensagem` obrigatória, sem espaços só, até 300 caracteres, única; `pagina >= 1`; `limite` entre 1 e 100.

### Exemplos com `curl`

```bash
curl http://127.0.0.1:5000/healthz
curl 'http://127.0.0.1:5000/api/v1/elogios?pagina=1&limite=5&categoria=amor'
curl http://127.0.0.1:5000/api/v1/elogios/1
curl 'http://127.0.0.1:5000/api/v1/elogios/aleatorio?chat_id=web&canal=web'
curl -X POST http://127.0.0.1:5000/api/v1/elogios \
  -H 'Content-Type: application/json' \
  -d '{"mensagem": "Você ilumina meu dia", "categoria": "animo"}'
curl -X PUT http://127.0.0.1:5000/api/v1/elogios/41 \
  -H 'Content-Type: application/json' -d '{"categoria": "amor"}'
curl -X DELETE http://127.0.0.1:5000/api/v1/elogios/41
curl -X POST http://127.0.0.1:5000/api/v1/elogios/curtidas \
  -H 'Content-Type: application/json' -d '{"elogio_id": 1, "chat_id": "123456789"}'
```

---

## 🖼️ Site

A página tem busca por ID, botão **✨ Surpreenda-me** (`/elogios/aleatorio`), **Copiar**, favoritos locais (`localStorage`), painel **Guardados**, exploração por categoria e contador de elogios (`/healthz`). Todo texto da API é inserido com `textContent` (nunca `innerHTML`), com `AbortController` (timeout de 10s) e estados de carregamento/erro.

---

## 🤖 Bot Telegram

O bot depende da API rodando e consome tudo por HTTP.

### 1. Criar o bot e liberar seu chat

1. Fale com [@BotFather](https://t.me/BotFather) no Telegram, envie `/newbot` e copie o **token** gerado.
2. Envie uma mensagem qualquer para o seu bot e descubra seu `chat_id`:
   - acesse `https://api.telegram.org/bot<SEU_TOKEN>/getUpdates` no navegador;
   - procure `"chat": {"id": 123456789, ...}`.
3. Copie `.env.example` para `.env` e preencha:

```text
BOT_TOKEN=seu_token_do_botfather
ALLOWED_CHAT_IDS=123456789
API_BASE_URL=http://127.0.0.1:5000
DAILY_HOUR=08:15
DAILY_TZ=America/Sao_Paulo
```

> Chats fora de `ALLOWED_CHAT_IDS` são ignorados (o `chat_id` aparece no log para você liberar depois). Sem `BOT_TOKEN`, `python run_bot.py` exibe uma instrução clara em vez de stack trace.

### 2. Rodar

```bash
make bot                       # ou: python run_bot.py
```

Comandos: `/start`, `/ajuda`, `/hoje`, `/surpresa`, `/mais`, `/curtir [nº]` (ou reação ❤️ na última mensagem), `/email <destino>` (quando SMTP configurado). Há rate limit de 10s por chat e job diário no horário/fuso configurados. Se a API cair, o bot loga, envia um fallback carinhoso e continua vivo.

### Personalização opcional (IA)

Preencha `OPENAI_API_KEY` (e opcionalmente `OPENAI_BASE_URL`, `OPENAI_MODEL`) no `.env` e edite `data/fatos.json` com apelido/gostos/datas reais. O módulo `bot/persona.py` reescreve o elogio com prompt curto e temperatura baixa, mantém cache por `(elogio_id, chat_id)` no dia e teto de 20 chamadas/dia. **Sem chave, com erro ou timeout, o bot envia o texto original** — a IA nunca impede o envio.

### Outros canais

- **E-mail:** configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `EMAIL_FROM` e opcionalmente `EMAIL_DIGEST_TO` (digest diário). Use `/email <destino>`.
- **Discord:** adaptador opcional em `bot/adapters/discord.py` (`pip install discord.py` + `DISCORD_TOKEN`).
- **WhatsApp:** apenas documentado em `WHATSAPP.md` (Meta Cloud API, templates aprovados, janela de 24h; sem bibliotecas não oficiais).

---

## 🐳 Deploy

### Docker Compose (API + bot no mesmo host)

```bash
cp .env.example .env            # preencha BOT_TOKEN e ALLOWED_CHAT_IDS
docker compose up -d --build
```

- A API sobe em `http://localhost:5000` com `gunicorn -w 2` (usuário não-root).
- O bot aguarda o healthcheck da API e usa `API_BASE_URL=http://api:5000`.
- O volume `./instance:/app/instance` mantém o SQLite persistente mesmo ao recriar os containers.
- Health check: `GET /healthz`.

### Plataforma gratuita (Render) — site público protegido

O repositório inclui `render.yaml`, então o deploy pode ser feito por **Blueprint** ou manualmente:

1. Entre na Render com o GitHub e clique em **New → Web Service** → selecione `MARC0S-05/ApiELogios` (branch `main`); ou use **New → Blueprint** e escolha este repositório.
2. Runtime **Docker** (`Dockerfile`), plano **Free**, **Health Check Path:** `/healthz`.
3. Variáveis de ambiente (nenhum segredo é necessário para o site):
   ```text
   API_SOMENTE_LEITURA=1
   DATABASE_PATH=/app/instance/elogios.db
   TZ=America/Sao_Paulo
   ```
   `PORT` é injetada automaticamente pela Render.
4. Clique em **Create Web Service** e acesse a URL gerada (`https://api-elogios.onrender.com`).

**Proteção para exposição pública:**
- `API_SOMENTE_LEITURA=1` bloqueia `POST`, `PUT`, `DELETE` e `POST /curtidas` com `403 {"erro": "Esta API está em modo somente leitura"}`. Buscas, `/healthz` e `/elogios/aleatorio` continuam funcionando.
- Rate limit leve em memória por IP: `RATE_LIMIT_MAX` (default `60`) requisições a cada `RATE_LIMIT_WINDOW` segundos (default `60`), com `429` e header `Retry-After`. `/` e `/static/` não são limitados. Com múltiplos workers, cada processo tem seu contador.

**Limitações do plano Free:** o sistema de arquivos é efêmero (elogios criados/deletados somem no restart, mas o seed restaura os 40 iniciais) e o serviço hiberna após inatividade (~30s na primeira visita). Para persistência, use um plano com Disk persistente em `/app/instance`, PythonAnywhere ou um VPS.

**Bot depois:** suba um **Background Worker** (mesmo Dockerfile, Start Command `python run_bot.py`) com `BOT_TOKEN`, `ALLOWED_CHAT_IDS`, `API_BASE_URL=<URL pública da API>` e `DAILY_TZ`; ou mantenha o bot no seu PC/compose apontando para a URL pública.

> Nunca coloque o banco dentro da imagem nem commite `.env` ou `*.db`.

### Backup e restauração

```bash
./scripts/backup_db.sh          # cria backups/elogios-YYYY-MM-DD.db (mantém os 7 últimos)
```

O script usa a API de backup do `sqlite3` (consistente mesmo com WAL ativo). Para restaurar, pare a API/bot, substitua `instance/elogios.db` pelo backup desejado e reinicie.

---

## ♻️ Reutilizar como módulo

O pacote `app/` não tem estado global: cada app recebe seu próprio banco por configuração.

```python
from flask import Flask
from app import create_app
from app.blueprints.elogios import elogios_bp

# Opção 1: app completa (com /healthz e contrato v1)
api = create_app("production", database_path="/dados/elogios.db", serve_web=False)

# Opção 2: montar o Blueprint em qualquer outra app Flask
site = Flask(__name__)
site.config["DATABASE_PATH"] = "/dados/elogios.db"
site.register_blueprint(elogios_bp, url_prefix="/api/v1/elogios")
```

Em outro projeto, instale as dependências com `pip install -r api/requirements.txt` e aponte `DATABASE_PATH` para o banco desejado.
