from datetime import datetime, timezone
from email.message import Message
from zoneinfo import ZoneInfo

import pytest

from incidentdesk.ingest.dedupe import dedupe
from incidentdesk.ingest.email_parser import from_email, reported_at
from incidentdesk.ingest.webhook import Draft, from_monitoring

PAYLOAD = {"labels": {"service": "checkout-api"}, "summary": " Checkout API: error rate above 5% ", "severity": "high",
           "fired_at": 1792004400, "fingerprint": "a1b2"}


def test_monitoring_alert_becomes_a_draft():
    draft = from_monitoring(PAYLOAD)
    assert draft.severity == "major" and draft.title == "Checkout API: error rate above 5%"
    assert draft.opened_at == datetime(2026, 10, 14, 19, 0, tzinfo=timezone.utc)


def test_email_time_uses_the_customer_time_zone():
    msg = Message()
    msg["Subject"] = "Login   is down"
    msg["Reported-Time"] = "2026-10-14 23:30"
    msg["Reported-TZ"] = "Europe/Lisbon"
    msg["Message-ID"] = "<m1@example>"
    draft = from_email(msg, "login-service")
    assert draft.title == "Login is down" and draft.severity == "critical"
    assert draft.opened_at == datetime(2026, 10, 14, 22, 30, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "zone,wall,expected",
    [
        ("America/Chicago", "2026-03-08 02:30", datetime(2026, 3, 8, 8, 30, tzinfo=timezone.utc)),
        ("America/Chicago", "2026-11-01 01:30", datetime(2026, 11, 1, 7, 30, tzinfo=timezone.utc)),
        ("Europe/Dublin", "2026-10-25 01:30", datetime(2026, 10, 25, 0, 30, tzinfo=timezone.utc)),
    ],
)
def test_email_wall_time_matches_pytz_transition_choice(zone, wall, expected):
    msg = Message()
    msg["Reported-Time"] = wall
    msg["Reported-TZ"] = zone
    assert reported_at(msg) == expected


def test_repeated_alert_within_ten_minutes_is_a_duplicate():
    first = from_monitoring(PAYLOAD)
    again = from_monitoring({**PAYLOAD, "fired_at": PAYLOAD["fired_at"] + 240})
    later = from_monitoring({**PAYLOAD, "fired_at": PAYLOAD["fired_at"] + 3600})
    kept, duplicates = dedupe([later, again, first])
    assert kept == [first, later] and duplicates == [again]


def test_dedupe_uses_elapsed_time_across_a_fall_back_fold():
    chicago = ZoneInfo("America/Chicago")
    first = Draft("checkout-api", "same alert", "major", datetime(2026, 11, 1, 1, 55, tzinfo=chicago, fold=0),
                  "monitoring", "fold")
    later = Draft("checkout-api", "same alert", "major", datetime(2026, 11, 1, 1, 15, tzinfo=chicago, fold=1),
                  "monitoring", "fold")
    kept, duplicates = dedupe([later, first])
    assert kept == [first, later]
    assert duplicates == []
