<p align="center">
  <img src="./banner_v1.svg" alt="w17714m boot challenge" width="800px">
</p>


# API de Procesamiento de Mensajes

API REST (FastAPI) para validar, filtrar, enriquecer y persistir mensajes de chat en SQLite.

## Stack

- Python 3.13 + FastAPI + Pydantic v2 + SQLAlchemy + Alembic + SQLite
- Auth: **PyJWT** (Bearer) con renovación sliding vía header `X-Access-Token`
- Rate limit: slowapi
- Demo UI: Jinja2 + Bootstrap en `/ws-demo`
- Calidad: Pytest, Ruff, mypy, taskipy

## Requisitos

- Python **3.13+**

### Instalar uv (recomendado)

Documentación oficial: [Installing uv](https://docs.astral.sh/uv/getting-started/installation/)

```bash
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Setup con uv

```bash
uv sync --group dev
cp .env.example .env
uv run task migrate
uv run task serve
```

App: http://127.0.0.1:8000  
Docs: http://127.0.0.1:8000/docs  
Demo WS: http://127.0.0.1:8000/ws-demo  

Credenciales demo (`.env`): `admin` / `admin123`

## Setup alternativo con pip

Si no usas `uv` (crea el venv con Python 3.13):

```bash
# Windows
py -3.13 -m venv .venv && .venv\Scripts\activate

# macOS / Linux
python3.13 -m venv .venv && source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env   # Windows: copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Tests / calidad: `pytest` · `ruff check .` · `mypy app`

## Variables de entorno

| Variable | Descripción | Ejemplo |
|----------|-------------|---------|
| `DATABASE_URL` | Conexión SQLite | `sqlite:///./messages.db` |
| `JWT_SECRET` | Secreto HS256 (≥32 chars) | `change-me-to-a-long-random-secret-key-32chars` |
| `JWT_ALGORITHM` | Algoritmo JWT | `HS256` |
| `JWT_EXPIRE_MINUTES` | TTL del access token | `60` |
| `AUTH_USERNAME` | Usuario demo | `admin` |
| `AUTH_PASSWORD` | Password demo | `admin123` |
| `AUTH_ENABLED` | Feature toggle JWT (`true`/`false`) | `true` |
| `BANNED_WORDS` | Palabras filtradas (coma) | `spam,abuse,hate` |
| `RATE_LIMIT` | Límite slowapi | `30/minute` |
| `CORS_ORIGINS` | Orígenes permitidos (JSON) | `["http://localhost:8000"]` |
| `ENABLE_PUBLIC_DOCS` | Habilita `/docs` y `/redoc` | `true` |
| `LOG_FORMAT` | `text` o `json` | `text` |
| `LOG_LEVEL` | Nivel de logging | `INFO` |

Plantilla: `.env.example`.

## Comandos (taskipy)

Con `uv`: `uv run task <nombre>`. Si `task` está en el PATH: `task <nombre>`.

| Comando | Acción |
|---------|--------|
| `task migrate` | Alembic upgrade |
| `task serve` | API con reload |
| `task lint` | Ruff check + format |
| `task lint_fix` | Ruff check --fix + format |
| `task typecheck` | mypy |
| `task test` | Pytest + cobertura |
| `task coverage` | Pytest + reporte HTML |
| `task docker` | Compose up --build |

## Flujo rápido (curl)

```bash
# 1) Login
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' | python -c "import sys,json; print(json.load(sys.stdin)['data']['access_token'])")

# 2) Crear mensaje (guardar X-Access-Token si viene)
curl -i -X POST http://127.0.0.1:8000/api/messages \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message_id": "msg-123456",
    "session_id": "session-abcdef",
    "content": "Hola, como puedo ayudarte hoy?",
    "timestamp": "2023-06-15T14:30:00Z",
    "sender": "system"
  }'

# 3) Listar sesión
curl -s http://127.0.0.1:8000/api/messages/session-abcdef \
  -H "Authorization: Bearer $TOKEN"
```

En respuestas **2xx** autenticadas, si aparece `X-Access-Token`, reemplaza `$TOKEN` con ese valor.

## API

### Auth

`POST /api/auth/login`

```json
{ "username": "admin", "password": "admin123" }
```

Respuesta: `access_token`, `token_type`, `expires_in`.

Usar en requests: `Authorization: Bearer <token>`.

Feature toggle: `AUTH_ENABLED=true` (default) exige JWT en `/api/messages` y WS.
Con `AUTH_ENABLED=false` los mensajes y el WebSocket funcionan sin token (útil para demos).

Tras cada request autenticado **2xx** a `/api/*` (solo si auth está habilitada), la API puede devolver `X-Access-Token` con un JWT renovado. El cliente debe reemplazar el token local.

### Mensajes

`POST /api/messages` (auth requerida)

```json
{
  "message_id": "msg-123456",
  "session_id": "session-abcdef",
  "content": "Hola, como puedo ayudarte hoy?",
  "timestamp": "2023-06-15T14:30:00Z",
  "sender": "system"
}
```

`GET /api/messages/{session_id}?limit=50&offset=0&sender=user&q=hola` (auth requerida)

### WebSocket

`WS /ws/sessions/{session_id}?token=<jwt>`

Evento: `{ "type": "message.created", "data": { ... } }`

### Health

`GET /health` → `{ "status": "ok" }`

## Códigos de error

| Código | HTTP |
|--------|------|
| INVALID_FORMAT / MISSING_FIELD | 400 / 422 |
| INAPPROPRIATE_CONTENT | 400 |
| DUPLICATE_MESSAGE | 409 |
| NOT_FOUND | 404 |
| UNAUTHORIZED / TOKEN_EXPIRED | 401 |
| RATE_LIMITED | 429 |
| INTERNAL_ERROR | 500 |

Envelope:

```json
{
  "status": "error",
  "error": { "code": "...", "message": "...", "details": "..." }
}
```

## Pruebas

```bash
uv run task test
```

Meta: cobertura ≥ 80% en `app/`.

## Docker

```bash
uv run task docker
```

Al arrancar, el entrypoint crea `/data`, aplica `alembic upgrade head` y levanta gunicorn.
Compose monta el volumen `sqlite_data` en `/data` (`DATABASE_URL=sqlite:////data/messages.db`).

## Arquitectura

```text
API → Service → Repository → Model/DB
         ↓
   Schemas / Enums / AppError
```

Pipeline: validate → filter palabras → enrich metadata → persist.
