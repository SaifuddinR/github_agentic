import pytest
from sqlalchemy import func, select

from incidentdesk.models import Service, Subscription

pytestmark = pytest.mark.db

URL = "/mobile/v1/subscriptions"
BODY = {"engineer": "a.reyes", "services": ["login-service"], "min_priority": "P2"}


@pytest.fixture
def services(db):
    db.add_all([
        Service(slug="login-service", name="Login", team="identity", rotation="amer"),
        Service(slug="checkout-api", name="Checkout", team="sales", rotation="amer"),
    ])
    db.commit()


@pytest.mark.parametrize("priority", ["P1", "P2", "P3", "P4"])
def test_create_returns_documented_fields(client, services, priority):
    body = {**BODY, "services": ["checkout-api", "login-service", "checkout-api"], "min_priority": priority}

    response = client.post(URL, json=body)

    assert response.status_code == 201
    result = response.json()
    assert isinstance(result["id"], int) and result["id"] > 0
    assert result == {"id": result["id"], **body}


@pytest.mark.parametrize("field", ["engineer", "services", "min_priority"])
def test_create_requires_all_fields(client, services, field):
    body = {key: value for key, value in BODY.items() if key != field}

    assert client.post(URL, json=body).status_code == 422


@pytest.mark.parametrize("priority", ["P0", "P5", "p2", "", None])
def test_create_rejects_invalid_priority(client, services, priority):
    assert client.post(URL, json={**BODY, "min_priority": priority}).status_code == 422


@pytest.mark.parametrize("slugs", [["unknown"], ["login-service", "unknown"]])
def test_unknown_service_rejects_entire_subscription(client, db, services, slugs):
    response = client.post(URL, json={**BODY, "services": slugs})

    assert response.status_code == 422
    assert db.scalar(select(func.count()).select_from(Subscription)) == 0


def test_create_allows_empty_services_and_engineer(client):
    body = {"engineer": "", "services": [], "min_priority": "P2"}

    response = client.post(URL, json=body)

    assert response.status_code == 201
    result = response.json()
    assert result == {"id": result["id"], **body}
    assert client.get(URL, params={"engineer": ""}).json() == [result]


def test_list_returns_only_requested_engineers_subscriptions(client, services):
    first = client.post(URL, json=BODY)
    other = client.post(URL, json={**BODY, "engineer": "b.chen"})
    second = client.post(URL, json={**BODY, "services": ["checkout-api"], "min_priority": "P1"})
    assert [first.status_code, other.status_code, second.status_code] == [201, 201, 201]

    response = client.get(URL, params={"engineer": "a.reyes"})

    assert response.status_code == 200
    assert sorted(response.json(), key=lambda item: item["id"]) == [first.json(), second.json()]
    assert client.get(URL, params={"engineer": "b.chen"}).json() == [other.json()]


def test_list_with_no_subscriptions_returns_empty_array(client):
    response = client.get(URL, params={"engineer": "nobody"})
    assert response.status_code == 200
    assert response.json() == []


def test_list_requires_engineer(client):
    assert client.get(URL).status_code == 422
