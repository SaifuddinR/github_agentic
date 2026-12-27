from datetime import datetime
from datetime import timezone
from zoneinfo import ZoneInfo

import pytest

from incidentdesk.notify.chat import opened_message
from incidentdesk.notify.digest import next_digest_at
from incidentdesk.notify.email import incident_email
from tests.conftest import chicago, make_incident


def test_email_shows_the_service_time():
    email = incident_email(make_incident(), ["oncall@demosoft.example"])
    assert email.subject == "[P2] INC-4821 Login fails for some customers"
    assert "Opened: 2026-10-13 14:00 CDT" in email.body


def test_chat_message_shows_utc():
    assert "opened 19:00 UTC" in opened_message(make_incident(), ["team:identity"])


def test_digest_goes_out_at_eight_in_the_recipient_time_zone():
    singapore = ZoneInfo("Asia/Singapore")
    at = next_digest_at("Asia/Singapore", chicago(2026, 10, 13, 14, 0))
    assert at == datetime(2026, 10, 14, 8, 0, tzinfo=singapore)


@pytest.mark.parametrize(
    "day,expected",
    [
        (datetime(2026, 3, 8, 7), "2026-03-08T13:00:00Z"),
        (datetime(2026, 11, 1, 7), "2026-11-01T14:00:00Z"),
    ],
)
def test_digest_scheduling_preserves_local_eight_across_dst(day, expected):
    tz = ZoneInfo("America/Chicago")
    at = next_digest_at("America/Chicago", day.replace(tzinfo=tz))
    expected_utc = datetime.fromisoformat(expected.replace("Z", "+00:00")).astimezone(timezone.utc)
    assert at.hour == 8
    assert at.astimezone(timezone.utc) == expected_utc
