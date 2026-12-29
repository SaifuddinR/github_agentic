from datetime import timedelta, timezone

import pytest

from incidentdesk.sla import breaches, sla_status, waiting_time
from tests.conftest import chicago, make_incident


@pytest.mark.parametrize(
    "priority,response,resolution",
    [
        ("P1", timedelta(minutes=15), timedelta(hours=4)),
        ("P2", timedelta(minutes=30), timedelta(hours=8)),
        ("P3", timedelta(hours=4), timedelta(days=3)),
        ("P4", timedelta(days=1), timedelta(days=10)),
    ],
)
def test_priority_targets(priority, response, resolution):
    opened = chicago(2026, 10, 13, 14)
    status = sla_status(make_incident(priority=priority, opened_at=opened), opened)

    assert status.response_due == opened.astimezone(timezone.utc) + response
    assert status.resolution_due == opened.astimezone(timezone.utc) + resolution
    assert not status.response_breached
    assert not status.resolution_breached


@pytest.mark.parametrize(
    "field,target,duration",
    [
        ("acknowledged_at", "response_breached", timedelta(minutes=15)),
        ("resolved_at", "resolution_breached", timedelta(hours=4)),
    ],
)
@pytest.mark.parametrize(
    "offset,breached",
    [
        (timedelta(microseconds=-1), False),
        (timedelta(0), False),
        (timedelta(microseconds=1), True),
    ],
)
def test_completed_target_boundary(field, target, duration, offset, breached):
    opened = chicago(2026, 10, 13, 14)
    incident = make_incident(priority="P1", opened_at=opened, **{field: opened + duration + offset})

    assert getattr(sla_status(incident, opened + timedelta(days=1)), target) is breached


@pytest.mark.parametrize(
    "target,duration",
    [("response_breached", timedelta(minutes=15)), ("resolution_breached", timedelta(hours=4))],
)
@pytest.mark.parametrize(
    "offset,breached",
    [
        (timedelta(microseconds=-1), False),
        (timedelta(0), False),
        (timedelta(microseconds=1), True),
    ],
)
def test_open_incident_breaches_only_after_due_time(target, duration, offset, breached):
    opened = chicago(2026, 10, 13, 14)
    incident = make_incident(priority="P1", opened_at=opened)

    assert getattr(sla_status(incident, opened + duration + offset), target) is breached


def test_completed_waiting_extends_resolution_not_response():
    opened = chicago(2026, 10, 13, 14)
    incident = make_incident(
        priority="P1",
        opened_at=opened,
        waiting_seconds=3600,
        acknowledged_at=opened + timedelta(minutes=16),
        resolved_at=opened + timedelta(hours=4, minutes=30),
    )
    status = sla_status(incident, opened + timedelta(hours=6))

    assert waiting_time(incident, opened + timedelta(hours=6)) == timedelta(hours=1)
    assert status.response_due == opened + timedelta(minutes=15)
    assert status.resolution_due == opened + timedelta(hours=5)
    assert status.response_breached
    assert not status.resolution_breached


@pytest.mark.parametrize("completed", [False, True])
@pytest.mark.parametrize(
    "offset,breached",
    [
        (timedelta(microseconds=-1), False),
        (timedelta(0), False),
        (timedelta(microseconds=1), True),
    ],
)
def test_waiting_adjusted_resolution_boundary(completed, offset, breached):
    opened = chicago(2026, 10, 13, 14)
    due = opened + timedelta(hours=5)
    at = due + offset
    incident = make_incident(
        priority="P1",
        opened_at=opened,
        waiting_seconds=3600,
        acknowledged_at=opened + timedelta(minutes=15),
        resolved_at=at if completed else None,
    )

    status = sla_status(incident, opened + timedelta(hours=6) if completed else at)
    assert status.resolution_due == due
    assert status.resolution_breached is breached
    assert not status.response_breached


def test_active_waiting_adds_to_previous_wait_without_pausing_response():
    opened = chicago(2026, 10, 13, 14)
    incident = make_incident(
        priority="P1",
        opened_at=opened,
        status="waiting",
        waiting_seconds=1800,
        waiting_since=opened + timedelta(hours=1),
    )
    now = opened + timedelta(hours=4, minutes=30)
    status = sla_status(incident, now)

    assert waiting_time(incident, now) == timedelta(hours=4)
    assert status.response_due == opened + timedelta(minutes=15)
    assert status.resolution_due == opened + timedelta(hours=8)
    assert status.response_breached
    assert not status.resolution_breached
    assert sla_status(incident, now + timedelta(hours=1)).resolution_due == opened + timedelta(hours=9)


def test_breaches_reports_each_breached_target_once():
    opened = chicago(2026, 10, 13, 14)
    now = opened + timedelta(hours=6)
    both = make_incident(key="INC-both", priority="P1", opened_at=opened)
    response = make_incident(
        key="INC-response", priority="P1", opened_at=opened, resolved_at=opened + timedelta(hours=1)
    )
    resolution = make_incident(
        key="INC-resolution", priority="P1", opened_at=opened, acknowledged_at=opened + timedelta(minutes=1)
    )
    neither = make_incident(
        key="INC-neither",
        priority="P1",
        opened_at=opened,
        acknowledged_at=opened + timedelta(minutes=1),
        resolved_at=opened + timedelta(hours=1),
    )

    assert breaches([both, response, resolution, neither], now) == [
        ("INC-both", "response"),
        ("INC-both", "resolution"),
        ("INC-response", "response"),
        ("INC-resolution", "resolution"),
    ]
