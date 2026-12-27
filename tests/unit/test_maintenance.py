from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from incidentdesk.maintenance.windows import in_maintenance, weekly_window
from incidentdesk.models import MaintenanceWindow
from tests.conftest import chicago


def test_weekly_window_is_sunday_two_to_four_local():
    start, end = weekly_window(chicago(2026, 10, 14, 12, 0))
    assert start == chicago(2026, 10, 11, 2, 0) and end == chicago(2026, 10, 11, 4, 0)


def test_inside_the_weekly_window():
    assert in_maintenance(1, chicago(2026, 10, 11, 3, 0), [])
    assert not in_maintenance(1, chicago(2026, 10, 11, 4, 0), [])


@pytest.mark.parametrize(
    "day,start_utc,end_utc,middle_utc",
    [
        (datetime(2026, 3, 8, 12), "2026-03-08T08:00:00Z", "2026-03-08T10:00:00Z",
         "2026-03-08T09:30:00Z"),
        (datetime(2026, 11, 1, 12), "2026-11-01T08:00:00Z", "2026-11-01T10:00:00Z",
         "2026-11-01T09:30:00Z"),
    ],
)
def test_weekly_window_preserves_transition_instants_and_membership(day, start_utc, end_utc, middle_utc):
    tz = ZoneInfo("America/Chicago")
    start, end = weekly_window(day.replace(tzinfo=tz))
    expected_start = datetime.fromisoformat(start_utc.replace("Z", "+00:00")).astimezone(timezone.utc)
    expected_end = datetime.fromisoformat(end_utc.replace("Z", "+00:00")).astimezone(timezone.utc)
    middle = datetime.fromisoformat(middle_utc.replace("Z", "+00:00")).astimezone(timezone.utc)
    assert start.astimezone(timezone.utc) == expected_start
    assert end.astimezone(timezone.utc) == expected_end
    assert end.astimezone(timezone.utc) - start.astimezone(timezone.utc) == timedelta(hours=2)
    assert in_maintenance(1, expected_start, [])
    assert in_maintenance(1, middle, [])
    assert not in_maintenance(1, expected_end, [])


def test_one_off_window_applies_only_to_its_service():
    window = MaintenanceWindow(service_id=2, starts_at=datetime(2026, 10, 13, 19, tzinfo=timezone.utc),
                               ends_at=datetime(2026, 10, 13, 20, tzinfo=timezone.utc), reason="Database upgrade")
    assert in_maintenance(2, chicago(2026, 10, 13, 14, 30), [window])
    assert not in_maintenance(1, chicago(2026, 10, 13, 14, 30), [window])
