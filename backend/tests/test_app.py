import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app import create_app


@pytest.fixture()
def client():
    # In-memory SQLite keeps the unit tests fast and free of external services.
    engine = create_engine(
        "sqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    app = create_app(engine=engine)
    app.testing = True
    with app.test_client() as c:
        yield c


def add(client, **overrides):
    payload = {
        "title": "Lunch",
        "amount": 250.5,
        "category": "Food",
        "spent_on": "2026-12-01",
    }
    payload.update(overrides)
    return client.post("/api/expenses", json=payload)


def test_health_and_ready(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}
    assert client.get("/api/ready").get_json() == {"status": "ready"}


def test_info_reports_hostname(client):
    body = client.get("/api/info").get_json()
    assert body["service"] == "spendwise-api"
    assert body["hostname"]


def test_categories(client):
    cats = client.get("/api/categories").get_json()
    assert "Food" in cats and "Other" in cats


def test_create_and_list(client):
    resp = add(client)
    assert resp.status_code == 201
    created = resp.get_json()
    assert created["title"] == "Lunch"
    assert created["amount"] == 250.5

    listing = client.get("/api/expenses").get_json()
    assert [e["id"] for e in listing] == [created["id"]]


def test_filter_by_category(client):
    add(client, title="Bus", category="Transport", amount=40)
    add(client, title="Dinner", category="Food", amount=300)
    only_food = client.get("/api/expenses?category=Food").get_json()
    assert [e["title"] for e in only_food] == ["Dinner"]


@pytest.mark.parametrize(
    "bad",
    [
        {"title": ""},
        {"amount": -5},
        {"amount": "abc"},
        {"amount": "NaN"},
        {"category": "Gambling"},
        {"spent_on": "not-a-date"},
    ],
)
def test_validation_errors(client, bad):
    resp = add(client, **bad)
    assert resp.status_code == 422
    assert resp.get_json()["fields"]


def test_body_must_be_json_object(client):
    resp = client.post("/api/expenses", data="nope", content_type="text/plain")
    assert resp.status_code == 400


def test_delete(client):
    expense_id = add(client).get_json()["id"]
    assert client.delete(f"/api/expenses/{expense_id}").status_code == 204
    assert client.delete(f"/api/expenses/{expense_id}").status_code == 404
    assert client.get("/api/expenses").get_json() == []


def test_summary(client):
    add(client, title="A", category="Food", amount=100)
    add(client, title="B", category="Food", amount=50)
    add(client, title="C", category="Rent", amount=1000)
    body = client.get("/api/summary").get_json()
    assert body["count"] == 3
    assert body["total"] == 1150
    assert body["by_category"][0] == {"category": "Rent", "total": 1000.0, "count": 1}


def test_empty_summary(client):
    body = client.get("/api/summary").get_json()
    assert body == {"total": 0.0, "count": 0, "by_category": []}


def test_metrics_endpoint_counts_requests(client):
    client.get("/api/health")
    text = client.get("/metrics").get_data(as_text=True)
    assert "http_requests_total" in text
    assert "http_request_duration_seconds" in text


def test_unknown_route_is_json_404(client):
    resp = client.get("/api/nope")
    assert resp.status_code == 404
    assert resp.get_json() == {"error": "not found"}
