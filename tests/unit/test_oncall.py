from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from incidentdesk.oncall.handoff import handoff_note
from incidentdesk.oncall.rotation import shifts
from incidentdesk.oncall.schedule import on_call
from tests.conftest import chicago, make_incident, make_service


def test_handoff_happens_monday_at_ten_local():
    before = chicago(2026, 10, 12, 9, 59)
    after = chicago(2026, 10, 12, 10, 0)
    assert on_call("amer", before) != on_call("amer", after)


def test_each_rotation_uses_its_own_time_zone():
    lisbon = ZoneInfo("Europe/Lisbon")
    at = datetime(2026, 10, 12, 10, 30, tzinfo=lisbon)
    assert on_call("emea", at) != on_call("emea", datetime(2026, 10, 12, 9, 30, tzinfo=lisbon))


def test_shift_table_keeps_ten_oclock_across_daylight_saving():
    table = shifts("amer", chicago(2026, 10, 27, 12, 0), weeks=2)
    tz = ZoneInfo("America/Chicago")
    assert [s.starts_at.astimezone(tz).hour for s in table] == [10, 10]
    assert table[0].ends_at == table[1].starts_at


@pytest.mark.parametrize(
    "start_day,first_start,first_end,elapsed",
    [
        (datetime(2026, 3, 3, 12), "2026-03-02T16:00:00Z", "2026-03-09T15:00:00Z",
         timedelta(days=6, hours=23)),
        (datetime(2026, 10, 27, 12), "2026-10-26T15:00:00Z", "2026-11-02T16:00:00Z",
         timedelta(days=7, hours=1)),
    ],
)
def test_shifts_keep_wall_handoff_and_elapsed_duration_across_dst(start_day, first_start, first_end, elapsed):
    tz = ZoneInfo("America/Chicago")
    table = shifts("amer", start_day.replace(tzinfo=tz), weeks=2)
    start = datetime.fromisoformat(first_start.replace("Z", "+00:00")).astimezone(timezone.utc)
    end = datetime.fromisoformat(first_end.replace("Z", "+00:00")).astimezone(timezone.utc)
    assert table[0].starts_at.astimezone(timezone.utc) == start
    assert table[0].ends_at.astimezone(timezone.utc) == end
    assert table[0].ends_at.astimezone(timezone.utc) - table[0].starts_at.astimezone(timezone.utc) == elapsed
    assert table[0].starts_at.hour == table[0].ends_at.hour == 10
    assert table[0].ends_at.astimezone(timezone.utc) == table[1].starts_at.astimezone(timezone.utc)


def test_handoff_note_says_when_there_are_no_open_incidents():
    note = handoff_note("amer", chicago(2026, 10, 12, 10, 0), [])

    assert note == "Handoff amer - Mon 12 Oct 10:00 CDT\nNo open incidents."


def test_handoff_note_lists_open_incidents_by_priority_then_open_time():
    incidents = [
        make_incident(key="INC-4821", priority="P2", opened_at=chicago(2026, 10, 12, 16)),
        make_incident(key="INC-4822", priority="P1", opened_at=chicago(2026, 10, 12, 16)),
        make_incident(key="INC-4823", priority="P2", opened_at=chicago(2026, 10, 12, 14)),
        make_incident(key="INC-4824", status="resolved"),
        make_incident(key="INC-4825", service=make_service(rotation="apac")),
    ]
    note = handoff_note("amer", chicago(2026, 10, 12, 10, 0), incidents)

    assert note.splitlines() == [
        "Handoff amer - Mon 12 Oct 10:00 CDT",
        "- INC-4822 P1 Login fails for some customers (open since Mon 16:00)",
        "- INC-4823 P2 Login fails for some customers (open since Mon 14:00)",
        "- INC-4821 P2 Login fails for some customers (open since Mon 16:00)",
    ]


def test_handoff_note_uses_rotation_timezone_across_daylight_saving():
    scenarios = [
        (
            chicago(2026, 10, 24, 12, 30),
            chicago(2026, 10, 24, 8, 15),
            "Handoff emea - Sat 24 Oct 18:30 WEST",
            "open since Sat 14:15",
        ),
        (
            chicago(2026, 10, 26, 12, 30),
            chicago(2026, 10, 26, 8, 15),
            "Handoff emea - Mon 26 Oct 17:30 WET",
            "open since Mon 13:15",
        ),
    ]

    for at, opened_at, heading, local_opened_at in scenarios:
        note = handoff_note(
            "emea",
            at,
            [make_incident(service=make_service(rotation="emea"), opened_at=opened_at)],
        )

        assert note.splitlines() == [
            heading,
            f"- INC-4821 P2 Login fails for some customers ({local_opened_at})",
        ]
