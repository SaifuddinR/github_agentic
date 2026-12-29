from datetime import datetime, timedelta, timezone

import pytest

from incidentdesk.models import Incident, Service, TimelineEvent

pytestmark = pytest.mark.db


@pytest.fixture
def login(db):
    service = Service(slug="login-service", name="Login Service", team="identity", rotation="amer",
                      customer_facing=True)
    db.add(service)
    db.commit()
    return service


def add_incidents(db, service, count):
    opened_at = datetime(2026, 10, 13, 19, 0, tzinfo=timezone.utc)
    incidents = [
        Incident(
            key=f"INC-{index + 1}",
            title=f"Incident {index + 1}",
            service=service,
            severity="major",
            priority="P2",
            status="open",
            opened_at=opened_at,
        )
        for index in range(count)
    ]
    db.add_all(incidents)
    db.commit()
    return incidents


def test_list_returns_mobile_item_fields_and_utc_timestamp(client, db, login):
    db.add(Incident(
        key="INC-4821",
        title="Login fails for some customers",
        service=login,
        severity="major",
        priority="P1",
        status="acknowledged",
        opened_at=datetime(2026, 10, 13, 19, 0, tzinfo=timezone.utc),
    ))
    db.commit()

    response = client.get("/mobile/v1/incidents")

    assert response.status_code == 200
    assert response.json() == {
        "items": [{
            "key": "INC-4821",
            "title": "Login fails for some customers",
            "service": "login-service",
            "priority": "P1",
            "status": "acknowledged",
            "opened_at": "2026-10-13T19:00:00Z",
        }],
        "next_page": None,
    }


def test_detail_returns_mobile_incident_fields_and_timeline(client, db, login):
    incident = Incident(
        key="INC-4821",
        title="Login fails for some customers",
        service=login,
        severity="major",
        priority="P1",
        status="acknowledged",
        opened_at=datetime(2026, 10, 13, 19, 0, tzinfo=timezone.utc),
    )
    db.add(incident)
    db.flush()
    db.add(TimelineEvent(
        incident=incident,
        at=datetime(2026, 10, 13, 19, 0, tzinfo=timezone.utc),
        kind="opened",
        note="",
    ))
    db.commit()

    response = client.get("/mobile/v1/incidents/INC-4821")

    assert response.status_code == 200
    assert response.json() == {
        "key": "INC-4821",
        "title": "Login fails for some customers",
        "service": "login-service",
        "priority": "P1",
        "status": "acknowledged",
        "opened_at": "2026-10-13T19:00:00Z",
        "timeline": [{
            "at": "2026-10-13T19:00:00Z",
            "kind": "opened",
            "note": "",
        }],
    }


def test_detail_returns_empty_timeline(client, db, login):
    db.add(Incident(
        key="INC-4821",
        title="Login fails for some customers",
        service=login,
        severity="major",
        priority="P1",
        status="open",
        opened_at=datetime(2026, 10, 13, 19, 0, tzinfo=timezone.utc),
    ))
    db.commit()

    response = client.get("/mobile/v1/incidents/INC-4821")

    assert response.status_code == 200
    assert response.json()["timeline"] == []


def test_detail_orders_timeline_oldest_first(client, db, login):
    incident = Incident(
        key="INC-4821",
        title="Login fails for some customers",
        service=login,
        severity="major",
        priority="P1",
        status="acknowledged",
        opened_at=datetime(2026, 10, 13, 19, 0, tzinfo=timezone.utc),
    )
    db.add(incident)
    db.flush()
    db.add_all([
        TimelineEvent(
            incident=incident,
            at=datetime(2026, 10, 13, 19, 10, tzinfo=timezone.utc),
            kind="acknowledged",
            note="On-call responding",
        ),
        TimelineEvent(
            incident=incident,
            at=datetime(2026, 10, 13, 19, 0, tzinfo=timezone.utc),
            kind="opened",
            note="",
        ),
        TimelineEvent(
            incident=incident,
            at=datetime(2026, 10, 13, 19, 5, tzinfo=timezone.utc),
            kind="note",
            note="Investigating",
        ),
    ])
    db.commit()

    response = client.get("/mobile/v1/incidents/INC-4821")

    assert response.status_code == 200
    assert response.json()["timeline"] == [
        {"at": "2026-10-13T19:00:00Z", "kind": "opened", "note": ""},
        {"at": "2026-10-13T19:05:00Z", "kind": "note", "note": "Investigating"},
        {"at": "2026-10-13T19:10:00Z", "kind": "acknowledged", "note": "On-call responding"},
    ]


def test_detail_returns_exact_not_found_response(client):
    response = client.get("/mobile/v1/incidents/INC-404")

    assert response.status_code == 404
    assert response.json() == {"error": "not_found"}


@pytest.mark.parametrize("count", [0, 1, 20, 21, 40, 41])
def test_page_size_and_next_page(client, db, login, count):
    add_incidents(db, login, count)

    first_page = client.get("/mobile/v1/incidents")
    explicit_first_page = client.get("/mobile/v1/incidents", params={"page": 1})

    assert first_page.status_code == 200
    assert first_page.json() == explicit_first_page.json()
    assert len(first_page.json()["items"]) == min(count, 20)
    assert first_page.json()["next_page"] == (2 if count > 20 else None)

    for page in range(2, (count + 19) // 20 + 1):
        response = client.get("/mobile/v1/incidents", params={"page": page})
        expected_count = min(20, count - (page - 1) * 20)
        assert response.status_code == 200
        assert len(response.json()["items"]) == expected_count
        assert response.json()["next_page"] == (
            page + 1 if count > page * 20 else None
        )

    beyond_last_page = client.get("/mobile/v1/incidents", params={"page": (count + 19) // 20 + 1})
    assert beyond_last_page.status_code == 200
    assert beyond_last_page.json() == {"items": [], "next_page": None}


def test_excludes_resolved_and_orders_by_opened_at_then_id(client, db, login):
    opened_at = datetime(2026, 10, 13, 19, 0, tzinfo=timezone.utc)
    incidents = [
        Incident(
            key=f"INC-{index + 1}",
            title=f"Incident {index + 1}",
            service=login,
            severity="major",
            priority="P2",
            status=("resolved" if index % 4 == 0 else ("acknowledged", "waiting", "open")[index % 3]),
            opened_at=opened_at + timedelta(minutes=index // 3),
        )
        for index in range(30)
    ]
    db.add_all(incidents)
    db.flush()
    expected = sorted(
        (incident for incident in incidents if incident.status != "resolved"),
        key=lambda incident: (incident.opened_at, incident.id),
        reverse=True,
    )
    expected_keys = [incident.key for incident in expected]
    db.commit()

    first_page = client.get("/mobile/v1/incidents").json()
    second_page = client.get("/mobile/v1/incidents", params={"page": 2}).json()
    returned_keys = [item["key"] for item in first_page["items"] + second_page["items"]]

    assert returned_keys == expected_keys
    assert first_page["next_page"] == 2
    assert second_page["next_page"] is None


@pytest.mark.parametrize("page", ["0", "-1", "1.0", "1e2", "not-an-integer", ""])
def test_invalid_page_returns_422(client, page):
    response = client.get("/mobile/v1/incidents", params={"page": page})
    assert response.status_code == 422


def test_very_large_page_returns_empty_page(client):
    response = client.get("/mobile/v1/incidents", params={"page": 10**100})
    assert response.status_code == 200
    assert response.json() == {"items": [], "next_page": None}
