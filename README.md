# Atlas AI

An AI-powered Telegram assistant that acts like a knowledgeable colleague for
markets and finance — not a generic chatbot. It remembers who you are, tracks
what you care about, cuts through duplicate news, and tells you *why it
matters* and *what to do about it*.

Built with **FastAPI + Telegram Bot API + SQLAlchemy/SQLite + an
OpenAI-compatible LLM layer**, in a modular, provider-agnostic architecture.

---

## 1. Features

- **Conversational onboarding** — name, interests, industries, briefing
  schedule, notification preferences. Fully skippable at any point.
- **Long-term memory** — profile, interests, followed companies, notification
  settings and full conversation history persisted in SQLite.
- **Finance intelligence** — market updates, company news, earnings,
  regulatory updates and economic indicators, deduplicated, prioritized, and
  explained ("why it matters" + actionable takeaways).
- **AI conversation engine** — natural questions like *"what happened
  today?"*, *"compare Apple and Microsoft"*, *"explain this news"* with
  rolling conversational context.
- **Scheduled briefings** — `/morning`, `/evening`, `/weekly`, plus a
  background scheduler that proactively pushes them at the user's chosen
  time and timezone.
- **Swappable data providers** — News, Market Data and Search are each
  behind an abstract interface; ship with sane mock-data fallbacks so the
  bot runs out of the box with zero API keys, and become "real" the moment
  you add keys.
- **Telegram UX** — inline keyboards, typing indicators, concise
  Markdown-formatted messages.

---

## 2. Architecture

```
atlas-ai/
├── app/
│   ├── main.py                  # FastAPI app, startup/shutdown, webhook registration
│   ├── config.py                # Pydantic settings — all secrets/env vars
│   ├── database.py               # SQLAlchemy engine/session/Base
│   │
│   ├── models/                  # SQLAlchemy ORM models (the DB schema)
│   │   ├── user.py               # Users
│   │   ├── profile.py            # Profiles (interests, companies, verticals)
│   │   ├── conversation.py       # Conversations
│   │   ├── message.py            # Messages
│   │   ├── preference.py         # Preferences (notification/briefing settings)
│   │   └── briefing.py           # BriefingSchedules
│   │
│   ├── repositories/             # Data-access layer — the only place with raw queries
│   │   ├── user_repository.py
│   │   ├── conversation_repository.py
│   │   └── briefing_repository.py
│   │
│   ├── services/                 # Business logic layer
│   │   ├── user_service.py       # get-or-create user, profile/preference updates
│   │   ├── onboarding_service.py # conversational onboarding state machine
│   │   ├── briefing_service.py   # builds morning/evening/weekly briefings
│   │   ├── ai/
│   │   │   ├── llm_client.py     # OpenAI-compatible LLM abstraction (swap providers via env)
│   │   │   ├── prompts.py        # all prompt templates in one place
│   │   │   └── conversation_engine.py  # chat orchestration + light intent detection
│   │   └── finance/
│   │       ├── news_aggregator.py    # dedup + rank news across providers
│   │       ├── insight_generator.py  # LLM-generated "why it matters" analysis
│   │       └── providers/
│   │           ├── base.py                 # abstract provider interfaces
│   │           ├── news_provider.py        # NewsAPI-compatible implementation
│   │           ├── market_data_provider.py # Alpha Vantage-compatible implementation
│   │           └── search_provider.py      # Tavily-compatible implementation
│   │
│   ├── bot/                      # Everything Telegram-specific
│   │   ├── telegram_client.py    # thin async wrapper over the Bot API
│   │   ├── keyboards.py          # inline keyboard builders
│   │   ├── router.py             # dispatches updates to handlers
│   │   └── handlers/
│   │       ├── start.py          # /start
│   │       ├── onboarding.py     # onboarding text/callback replies
│   │       ├── chat.py           # free-text -> conversation engine
│   │       ├── briefing.py       # /morning /evening /weekly
│   │       └── settings.py       # /settings + toggles
│   │
│   ├── routers/                  # FastAPI HTTP routes
│   │   ├── webhook.py            # POST /webhook/{secret} — Telegram delivery endpoint
│   │   └── health.py             # GET /health
│   │
│   ├── scheduler/
│   │   └── jobs.py               # APScheduler job that fires due briefings every minute
│   │
│   └── utils/
│       └── logger.py             # centralised logging config
│
├── scripts/
│   └── poll.py                   # long-polling runner (no public HTTPS URL needed)
├── tests/                        # pytest unit tests
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

**Why this layering?** Routers/handlers never talk to the database directly —
they call services, which call repositories. Repositories are the only code
that writes SQLAlchemy queries. Provider classes are hidden behind abstract
base classes so News/Market/Search backends can be swapped by writing one new
class and changing a single import, without touching services, handlers, or
the scheduler. The LLM itself is abstracted the same way: `LLMClient` is an
ABC, `OpenAICompatibleClient` is the concrete implementation, and it works
against *any* OpenAI-compatible endpoint (OpenAI, Azure OpenAI, Groq,
Together, a local vLLM/Ollama server, etc.) via three env vars.

### Data flow for a chat message
`Telegram → /webhook/{secret} → TelegramUpdateRouter → handlers/chat.py →
ConversationEngine → (optionally) NewsAggregator + MarketDataProvider →
LLMClient → reply persisted + sent back`

### Data flow for a scheduled briefing
`APScheduler (every 60s) → BriefingRepository.get_due_schedules() →
BriefingService.build_briefing() → NewsAggregator + MarketDataProvider →
LLMClient → TelegramClient.send_message()`

---

## 3. Database Schema

| Table               | Purpose                                                        |
|---------------------|------------------------------------------------------------------|
| `users`              | One row per Telegram user; drives the onboarding state machine |
| `profiles`           | Name, interests, industries, followed companies, verticals     |
| `conversations`      | Threads grouping messages for context retrieval                |
| `messages`           | Individual chat turns (role + content + optional metadata)     |
| `preferences`        | Notification & briefing toggles, tone, delivery times          |
| `briefing_schedules` | Materialised, schedulable rows the scheduler polls every minute |

All tables are created automatically on startup via
`Base.metadata.create_all()` — no manual migration step needed for a fresh
install. (For schema changes after you have real user data in production,
add Alembic — it's intentionally left out here to keep the "clone and run"
experience simple.)

---

## 4. Setup

### Prerequisites
- Python 3.11+
- A Telegram bot token from [@BotFather](https://t.me/BotFather)
- An OpenAI-compatible API key (OpenAI, Azure OpenAI, Groq, etc.)
- (Optional) News/Market/Search API keys — the bot runs with realistic mock
  data if these are omitted, so you can demo it immediately.

### Local install

```bash
git clone <this-repo>
cd atlas-ai
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env: at minimum set TELEGRAM_BOT_TOKEN and LLM_API_KEY
```

### Running — two options

**Option A: Long polling (simplest, no public URL needed)**
Leave `TELEGRAM_WEBHOOK_URL` empty in `.env`, then in one terminal run the
API (for /health, briefings still fire via the scheduler embedded in
main.py) — but for pure local dev, the polling script is enough on its own:

```bash
python -m scripts.poll
```

**Option B: Webhook (production)**
Set `TELEGRAM_WEBHOOK_URL` in `.env` to your public HTTPS URL (e.g. behind
nginx, Fly.io, Render, an ngrok tunnel for testing), then run:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

On startup, Atlas AI automatically calls Telegram's `setWebhook` for you.

### Docker

```bash
docker compose up --build -d
```

This builds the image, mounts a named volume for the SQLite file so data
survives container restarts, and exposes port 8000. Set your `.env` file
(via `env_file: .env` in `docker-compose.yml`) before starting.

---

## 5. Configuration Reference (`.env`)

| Variable | Required | Description |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | ✅ | Token from BotFather |
| `TELEGRAM_WEBHOOK_URL` | for webhook mode | Public HTTPS base URL; omit to use long polling |
| `TELEGRAM_WEBHOOK_SECRET` | ✅ | Random string; forms part of the webhook path and is validated on every request |
| `LLM_API_KEY` | ✅ | Key for your OpenAI-compatible provider |
| `LLM_BASE_URL` | ✅ | e.g. `https://api.openai.com/v1` |
| `LLM_MODEL` | ✅ | e.g. `gpt-4o-mini` |
| `NEWS_API_KEY` | optional | NewsAPI.org-compatible key; mock data used if unset |
| `MARKET_DATA_API_KEY` | optional | Alpha Vantage-compatible key; mock data used if unset |
| `SEARCH_API_KEY` | optional | Tavily-compatible key; mock data used if unset |
| `DATABASE_URL` | ✅ | Defaults to local SQLite file |
| `APP_TIMEZONE` | ✅ | Default timezone for new users |

---

## 6. Commands

| Command | Description |
|---|---|
| `/start` | Begin conversational onboarding (or greet a returning user) |
| `/morning` | On-demand morning briefing |
| `/evening` | On-demand evening wrap-up |
| `/weekly` | On-demand weekly review |
| `/settings` | Toggle briefing types & notifications via inline buttons |
| `/help` | List commands and example natural-language prompts |

Natural language also works at any time once onboarding is complete, e.g.:
*"what happened today?"*, *"compare Apple and Microsoft"*, *"explain this
news"*, *"what changed since yesterday?"*.

---

## 7. Extending

- **Add a new data provider**: implement `NewsProviderBase` /
  `MarketDataProviderBase` / `SearchProviderBase` in
  `app/services/finance/providers/`, then swap the instantiation in the
  relevant facade (`NewsAggregator`, `MarketDataProvider`). No other code
  changes needed.
- **Add a new vertical beyond finance** (e.g. tech news): add a new
  provider set under `services/`, extend `Profile.preferred_verticals`
  handling, and add a new prompt template in `prompts.py`.
- **Swap SQLite for Postgres**: change `DATABASE_URL` — SQLAlchemy handles
  the rest. Add Alembic for migrations once you have production data.
- **Swap the LLM vendor**: change `LLM_BASE_URL` / `LLM_MODEL` /
  `LLM_API_KEY`. For a vendor with a different API shape (not
  OpenAI-compatible), implement a new `LLMClient` subclass and update the
  factory in `llm_client.py`.

---

## 8. Testing

```bash
pytest tests/ -v
```

Covers deduplication/ranking logic (the core of requirement 3) and the
onboarding state machine's integrity. The full webhook → onboarding → chat
pipeline has also been manually verified end-to-end against a mocked
Telegram API during development.

---

## 9. Production Notes

- The webhook endpoint processes updates in a `BackgroundTask` so Telegram
  gets an immediate `200 OK` — this avoids Telegram's automatic-retry
  duplicate delivery under LLM latency.
- The webhook path includes a random secret segment *and* Telegram's
  `X-Telegram-Bot-Api-Secret-Token` header is validated, so put this behind
  HTTPS (a reverse proxy like Caddy/nginx or a platform that terminates TLS
  for you — Telegram requires HTTPS for webhooks).
- All external provider calls (news, market data, search, LLM) fail soft —
  errors are logged and the pipeline continues with whatever data it does
  have, rather than crashing the user-facing reply.
- SQLite is fine for small/medium deployments; for high concurrency, switch
  `DATABASE_URL` to Postgres — no application code changes required thanks
  to the repository layer.
