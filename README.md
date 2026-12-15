# SpendWise

A complete 3-tier expense tracker: **Nginx** (web) → **Flask** (app) → **PostgreSQL** (data).

```
Browser ──► WEB TIER  Nginx :8080  ──/api──►  APP TIER  Flask/gunicorn :5000  ──►  DATA TIER  PostgreSQL :5432
            serves frontend/                  REST API + metrics                   expenses table
```

| Tier | Tech | Folder |
|------|------|--------|
| Web | Nginx, plain HTML / CSS / JS | `nginx/`, `frontend/` |
| App | Python 3.12, Flask, SQLAlchemy, gunicorn | `backend/` |
| Data | PostgreSQL 16 | `db/init.sql` |

## Run all three tiers

You need Python 3.12+, PostgreSQL and Nginx installed on your machine.

**1. Database**

```bash
sudo -u postgres psql -c "CREATE USER spendwise WITH PASSWORD 'change-me';"
sudo -u postgres psql -c "CREATE DATABASE spendwise OWNER spendwise;"
PGPASSWORD=change-me psql -h localhost -U spendwise -d spendwise -f db/init.sql   # optional sample data
```

**2. Backend** (terminal 1)

```bash
cd backend
pip install -r requirements.txt
DB_HOST=localhost DB_NAME=spendwise DB_USER=spendwise DB_PASSWORD=change-me \
  gunicorn --bind 127.0.0.1:5000 --workers 1 --threads 4 "app:create_app()"
```

**3. Web tier** (terminal 2, from the project root)

```bash
nginx -p "$PWD" -c nginx/nginx.conf
```

Open **http://localhost:8080**.

### Quick try without PostgreSQL or Nginx

Flask can use a SQLite file and serve the UI itself:

```bash
cd backend
pip install -r requirements.txt
DATABASE_URL=sqlite:///dev.db FRONTEND_DIR=../frontend python -m flask --app "app:create_app()" run --port 5000
# open http://localhost:5000
```

### Tests (no database needed)

```bash
cd backend && pip install -r requirements-dev.txt && python -m pytest -q
```

## Configuration

Environment variables only. See `.env.example`.

| Variable | Default | Meaning |
|----------|---------|---------|
| `DB_HOST` `DB_PORT` `DB_NAME` `DB_USER` `DB_PASSWORD` | localhost / 5432 / spendwise / spendwise / change-me | PostgreSQL connection |
| `DATABASE_URL` | unset | Full SQLAlchemy URL, overrides the `DB_*` variables |
| `APP_ENV`, `APP_VERSION` | local, dev | Labels shown in the UI header |
| `LOG_LEVEL` | INFO | Python log level (logs go to stdout) |
| `FRONTEND_DIR` | unset | Quick-try mode only: serve the UI from Flask |

The API creates its table on startup and keeps retrying for about a minute if the database is not up yet. Keep gunicorn at one worker, because the Prometheus counters are kept in memory per process.

## API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/health` | Liveness: process is up, never touches the DB |
| GET | `/api/ready` | Readiness: can reach the DB, otherwise 503 |
| GET | `/api/info` | Hostname, version, environment |
| GET | `/api/categories` | Allowed categories |
| GET | `/api/expenses?category=Food` | List, newest first, max 500 |
| POST | `/api/expenses` | Create `{title, amount, category, spent_on}` |
| DELETE | `/api/expenses/<id>` | Delete |
| GET | `/api/summary` | Total, count, totals per category |
| GET | `/metrics` | Prometheus metrics (not proxied by Nginx) |

## Project layout

```
spendwise/
├── nginx/nginx.conf         web tier: static files + /api reverse proxy
├── frontend/                index.html, style.css, app.js
├── backend/
│   ├── app.py               the whole API
│   ├── tests/test_app.py    17 unit tests
│   ├── requirements.txt
│   └── requirements-dev.txt
├── db/init.sql              schema + sample data
└── .env.example
```
