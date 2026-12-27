from datetime import datetime, timedelta

import pytest
import pytz

from incidentdesk import timeutil
from incidentdesk.config import settings


def test_parse_utc_reads_z_and_offsets():
    assert timeutil.parse_utc("2026-10-13T19:00:00Z") == pytz.utc.localize(datetime(2026, 10, 13, 19, 0))
    assert timeutil.parse_utc("2026-10-13T14:00:00-05:00") == pytz.utc.localize(datetime(2026, 10, 13, 19, 0))


def test_parse_utc_takes_a_naive_string_as_utc():
    assert timeutil.parse_utc("2026-10-13T19:00:00").tzinfo is not None


def test_now_can_be_pinned(monkeypatch):
    monkeypatch.setenv("INCIDENTDESK_NOW", "2026-10-15T15:00:00Z")
    assert timeutil.now() == pytz.utc.localize(datetime(2026, 10, 15, 15, 0))


def test_local_datetime_handles_daylight_saving():
    before = timeutil.local_datetime(2026, 10, 31, 12, 0)
    after = timeutil.local_datetime(2026, 11, 2, 12, 0)
    assert before.utcoffset().total_seconds() == -5 * 3600
    assert after.utcoffset().total_seconds() == -6 * 3600


@pytest.mark.parametrize(
    "zone,wall,offset,utc",
    [
        ("America/Chicago", (2026, 1, 13, 12, 0), -360, "2026-01-13T18:00:00Z"),
        ("America/Chicago", (2026, 3, 8, 2, 30), -360, "2026-03-08T08:30:00Z"),
        ("America/Chicago", (2026, 11, 1, 1, 30), -360, "2026-11-01T07:30:00Z"),
        ("Europe/Dublin", (2026, 1, 13, 12, 0), 0, "2026-01-13T12:00:00Z"),
        ("Europe/Dublin", (2026, 3, 29, 1, 30), 0, "2026-03-29T01:30:00Z"),
        ("Europe/Dublin", (2026, 10, 25, 1, 30), 60, "2026-10-25T00:30:00Z"),
        ("Australia/Lord_Howe", (2026, 10, 4, 2, 15), 630, "2026-10-03T15:45:00Z"),
        ("Australia/Lord_Howe", (2026, 4, 5, 1, 45), 630, "2026-04-04T15:15:00Z"),
    ],
)
def test_local_datetime_matches_pytz_wall_time_defaults(monkeypatch, zone, wall, offset, utc):
    monkeypatch.setenv("INCIDENTDESK_TIMEZONE", zone)
    settings.cache_clear()
    local = timeutil.local_datetime(*wall)
    assert local.replace(tzinfo=None) == datetime(*wall)
    assert local.utcoffset() == timedelta(minutes=offset)
    assert local.astimezone(pytz.utc) == timeutil.parse_utc(utc)


def test_invalid_service_timezone_fails_when_settings_are_read(monkeypatch):
    monkeypatch.setenv("INCIDENTDESK_TIMEZONE", "Invalid/Timezone")
    settings.cache_clear()
    with pytest.raises(KeyError):
        settings()


def test_to_local_normalizes_nonexistent_local_time():
    local = timeutil.local_datetime(2026, 3, 8, 2, 30)
    normalized = timeutil.to_local(local)
    assert normalized.replace(tzinfo=None) == datetime(2026, 3, 8, 3, 30)
    assert normalized.utcoffset() == timedelta(hours=-5)
    assert normalized.astimezone(pytz.utc) == timeutil.parse_utc("2026-03-08T08:30:00Z")


def test_to_local_uses_existing_casablanca_offset(monkeypatch):
    monkeypatch.setenv("INCIDENTDESK_TIMEZONE", "Africa/Casablanca")
    settings.cache_clear()
    local = timeutil.to_local(timeutil.parse_utc("2026-09-25T12:00:00Z"))
    assert local.replace(tzinfo=None) == datetime(2026, 9, 25, 13)
    assert local.utcoffset() == timedelta(hours=1)


def test_business_hours():
    assert timeutil.is_business_hours(timeutil.local_datetime(2026, 10, 13, 9, 0))
    assert not timeutil.is_business_hours(timeutil.local_datetime(2026, 10, 13, 18, 0))
    assert not timeutil.is_business_hours(timeutil.local_datetime(2026, 10, 17, 12, 0))
