from datetime import date, datetime, timedelta, timezone

import pytest

from incidentdesk.reports.daily import daily_report, day_bounds
from incidentdesk.reports.mttr import mttr_by_service
from incidentdesk.reports.weekly import weekly_report
from tests.conftest import chicago, make_incident


def test_a_local_day_is_25_hours_when_clocks_go_back():
    start, end = day_bounds(date(2026, 11, 1))
    assert end - start == timedelta(hours=25)
    assert start.tzinfo == timezone.utc


@pytest.mark.parametrize(
    "day,start_utc,end_utc,duration",
    [
        (date(2026, 3, 8), datetime(2026, 3, 8, 6, tzinfo=timezone.utc),
         datetime(2026, 3, 9, 5, tzinfo=timezone.utc), timedelta(hours=23)),
        (date(2026, 11, 1), datetime(2026, 11, 1, 5, tzinfo=timezone.utc),
         datetime(2026, 11, 2, 6, tzinfo=timezone.utc), timedelta(hours=25)),
    ],
)
def test_day_report_bounds_and_membership_across_dst(day, start_utc, end_utc, duration):
    start, end = day_bounds(day)
    assert start == start_utc and end == end_utc
    assert end - start == duration
    at_start = make_incident(key="INC-start", opened_at=start)
    before_end = make_incident(key="INC-before-end", opened_at=end - timedelta(seconds=1))
    at_end = make_incident(key="INC-end", opened_at=end)
    assert daily_report([at_start, before_end, at_end], day)["opened"] == 2


def test_daily_report_counts_by_local_day():
    late = make_incident(key="INC-1", opened_at=chicago(2026, 10, 13, 23, 30))
    early = make_incident(key="INC-2", opened_at=chicago(2026, 10, 14, 0, 30), priority="P3")
    report = daily_report([late, early], date(2026, 10, 13))
    assert report["opened"] == 1 and report["by_priority"] == {"P2": 1}


def test_daily_report_treats_naive_database_timestamps_as_utc():
    incident = make_incident(opened_at=datetime(2026, 3, 8, 6, 0))
    assert daily_report([incident], date(2026, 3, 8))["opened"] == 1


def test_weekly_report_runs_monday_to_sunday():
    report = weekly_report([make_incident(opened_at=chicago(2026, 10, 18, 22, 0))], date(2026, 10, 14))
    assert report["week"] == "2026-10-12..2026-10-18" and report["opened"] == 1
    assert report["timezone"] == "America/Chicago"


def test_mttr_leaves_out_waiting_time():
    opened = chicago(2026, 10, 13, 14, 0)
    incident = make_incident(opened_at=opened, acknowledged_at=opened + timedelta(minutes=10),
                             resolved_at=opened + timedelta(minutes=70), waiting_seconds=600)
    assert mttr_by_service([incident], opened - timedelta(days=1)) == {"login-service": {"mtta_minutes": 10.0, "mttr_minutes": 60.0}}
