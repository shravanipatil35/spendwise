"""SpendWise API - the application tier of the 3-tier practice app.

Flask + SQLAlchemy Core + Prometheus metrics. All configuration comes from
environment variables so the same image runs unchanged in Docker Compose,
Kubernetes and on AWS (12-factor style).

Environment variables
---------------------
DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD   PostgreSQL connection
DATABASE_URL    optional full SQLAlchemy URL (overrides the DB_* variables)
APP_ENV         label shown in the UI (local / dev / prod ...)
APP_VERSION     label shown in the UI (set to the git SHA in CI)
LOG_LEVEL       INFO (default), DEBUG, WARNING ...
"""
from __future__ import annotations

import logging
import os
import socket
import time
from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    create_engine,
    delete,
    func,
    insert,
    select,
    text,
)
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import SQLAlchemyError

log = logging.getLogger("spendwise")

CATEGORIES = [
    "Food",
    "Transport",
    "Rent",
    "Utilities",
    "Shopping",
    "Health",
    "Entertainment",
    "Other",
]
MAX_AMOUNT = Decimal("99999999.99")

# --------------------------------------------------------------------------
# Data tier: table definition (db/init.sql mirrors this for the Postgres image)
# --------------------------------------------------------------------------
metadata = MetaData()
expenses = Table(
    "expenses",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("title", String(120), nullable=False),
    Column("amount", Numeric(12, 2), nullable=False),
    Column("category", String(50), nullable=False, server_default="Other"),
    Column("spent_on", Date, nullable=False, server_default=func.current_date()),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
)

# --------------------------------------------------------------------------
# Prometheus metrics (scraped from /metrics)
# NOTE: gunicorn runs ONE worker process (with threads) in the Dockerfile so
# these in-process counters stay accurate. With several workers you would
# need prometheus_client multiprocess mode.
# --------------------------------------------------------------------------
REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["endpoint"],
)
EXPENSES_CREATED = Counter("expenses_created_total", "Expenses created via the API")


def build_engine():
    """Create the SQLAlchemy engine from environment variables."""
    url = os.getenv("DATABASE_URL") or URL.create(
        "postgresql+psycopg2",
        username=os.getenv("DB_USER", "spendwise"),
        password=os.getenv("DB_PASSWORD", "change-me"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "spendwise"),
    )
    kwargs = {"pool_pre_ping": True}
    if make_url(url).get_backend_name() != "sqlite":
        kwargs.update(pool_size=5, max_overflow=5, pool_recycle=1800)
    return create_engine(url, **kwargs)


def init_db(engine, attempts: int = 30, delay: float = 2.0) -> bool:
    """Create tables, retrying while the database container/instance boots."""
    for attempt in range(1, attempts + 1):
        try:
            metadata.create_all(engine)
            log.info("database schema ready")
            return True
        except SQLAlchemyError as exc:
            log.warning(
                "database not ready (%s/%s): %s", attempt, attempts, type(exc).__name__
            )
            time.sleep(delay)
    return False


def validate(payload: dict):
    """Return (clean_values, errors) for an expense payload."""
    errors: dict[str, str] = {}

    title = str(payload.get("title") or "").strip()
    if not title or len(title) > 120:
        errors["title"] = "required, max 120 characters"

    amount = None
    try:
        amount = Decimal(str(payload.get("amount")))
        if not amount.is_finite() or amount <= 0 or amount > MAX_AMOUNT:
            raise InvalidOperation
        amount = amount.quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        errors["amount"] = "must be a positive number (max 99999999.99)"

    category = payload.get("category") or "Other"
    if category not in CATEGORIES:
        errors["category"] = "must be one of: " + ", ".join(CATEGORIES)

    spent_on = date.today()
    if payload.get("spent_on"):
        try:
            spent_on = date.fromisoformat(str(payload["spent_on"]))
        except ValueError:
            errors["spent_on"] = "must be an ISO date (YYYY-MM-DD)"

    values = {
        "title": title,
        "amount": amount,
        "category": category,
        "spent_on": spent_on,
    }
    return values, errors


def serialize(row) -> dict:
    return {
        "id": row.id,
        "title": row.title,
        "amount": float(row.amount),
        "category": row.category,
        "spent_on": row.spent_on.isoformat(),
    }


def create_app(engine=None, init_schema: bool = True) -> Flask:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    app = Flask(__name__)
    engine = engine or build_engine()

    if init_schema and not init_db(engine):
        # Keep running: /api/ready will report 503 so the orchestrator
        # stops routing traffic here instead of crash-looping the pod.
        log.error("could not initialise the database schema")

    # ---------------------------- observability ---------------------------
    @app.before_request
    def _start_timer():
        g.started = time.perf_counter()

    @app.after_request
    def _record_metrics(response):
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        if endpoint != "/metrics":
            LATENCY.labels(endpoint).observe(time.perf_counter() - g.started)
            REQUESTS.labels(request.method, endpoint, response.status_code).inc()
        return response

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)

    # ------------------------------ probes --------------------------------
    @app.get("/api/health")
    def health():
        """Liveness: the process is up. Never touches the database."""
        return jsonify(status="ok")

    @app.get("/api/ready")
    def ready():
        """Readiness: the process can reach its database."""
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return jsonify(status="ready")

    @app.get("/api/info")
    def info():
        """Shows which replica answered - handy for watching load balancing."""
        return jsonify(
            service="spendwise-api",
            version=os.getenv("APP_VERSION", "dev"),
            environment=os.getenv("APP_ENV", "local"),
            hostname=socket.gethostname(),
        )

    # ------------------------------ business ------------------------------
    @app.get("/api/categories")
    def categories():
        return jsonify(CATEGORIES)

    @app.get("/api/expenses")
    def list_expenses():
        stmt = (
            select(expenses)
            .order_by(expenses.c.spent_on.desc(), expenses.c.id.desc())
            .limit(500)
        )
        category = request.args.get("category")
        if category:
            stmt = stmt.where(expenses.c.category == category)
        with engine.connect() as conn:
            rows = conn.execute(stmt).all()
        return jsonify([serialize(r) for r in rows])

    @app.post("/api/expenses")
    def create_expense():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="JSON object body required"), 400
        values, errors = validate(payload)
        if errors:
            return jsonify(error="validation failed", fields=errors), 422
        with engine.begin() as conn:
            row = conn.execute(
                insert(expenses).values(**values).returning(expenses)
            ).one()
        EXPENSES_CREATED.inc()
        return jsonify(serialize(row)), 201

    @app.delete("/api/expenses/<int:expense_id>")
    def delete_expense(expense_id: int):
        with engine.begin() as conn:
            result = conn.execute(delete(expenses).where(expenses.c.id == expense_id))
        if result.rowcount == 0:
            return jsonify(error="expense not found"), 404
        return "", 204

    @app.get("/api/summary")
    def summary():
        with engine.connect() as conn:
            total, count = conn.execute(
                select(
                    func.coalesce(func.sum(expenses.c.amount), 0),
                    func.count(expenses.c.id),
                )
            ).one()
            rows = conn.execute(
                select(
                    expenses.c.category,
                    func.sum(expenses.c.amount).label("total"),
                    func.count(expenses.c.id).label("count"),
                )
                .group_by(expenses.c.category)
                .order_by(func.sum(expenses.c.amount).desc())
            ).all()
        return jsonify(
            total=float(total),
            count=count,
            by_category=[
                {"category": r.category, "total": float(r.total), "count": r.count}
                for r in rows
            ],
        )

    # ------------------- optional: serve the UI for local dev -------------
    # Set FRONTEND_DIR=../frontend to run UI + API from one process, with no
    # web server in front. Leave it unset when a separate web tier serves the UI.
    frontend_dir = os.getenv("FRONTEND_DIR")
    if frontend_dir:
        from flask import send_from_directory

        @app.get("/")
        def index():
            return send_from_directory(frontend_dir, "index.html")

        @app.get("/<path:name>")
        def frontend_files(name):
            return send_from_directory(frontend_dir, name)

    # ------------------------------- errors -------------------------------
    @app.errorhandler(SQLAlchemyError)
    def database_error(exc):
        log.error("database error: %s", exc)
        return jsonify(error="database unavailable"), 503

    @app.errorhandler(404)
    def not_found(_exc):
        return jsonify(error="not found"), 404

    @app.errorhandler(405)
    def method_not_allowed(_exc):
        return jsonify(error="method not allowed"), 405

    return app
