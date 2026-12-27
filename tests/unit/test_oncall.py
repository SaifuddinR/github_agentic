from datetime import datetime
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


def test_handoff_note_lists_open_incidents_of_the_rotation():
    note = handoff_note("amer", chicago(2026, 10, 12, 10, 0), [
        make_incident(),
        make_incident(key="INC-4822", status="resolved"),
        make_incident(key="INC-4823", service=make_service(rotation="emea")),
    ])
    assert "INC-4821" in note and "INC-4822" not in note
    assert "INC-4823" not in note


def test_handoff_note_says_when_there_are_no_open_incidents():
    note = handoff_note("amer", chicago(2026, 10, 12, 10, 0), [])
    assert note == "Handoff amer - Mon 12 Oct 10:00 CDT\nNo open incidents."


def test_handoff_note_sorts_by_priority_then_opened_time():
    incidents = [
        make_incident(key="INC-4", priority="P3", opened_at=chicago(2026, 10, 12, 8)),
        make_incident(key="INC-2", priority="P1", opened_at=chicago(2026, 10, 13, 14)),
        make_incident(key="INC-3", priority="P2", opened_at=chicago(2026, 10, 12, 11)),
        make_incident(key="INC-1", priority="P1", opened_at=chicago(2026, 10, 12, 9)),
    ]

    note = handoff_note("amer", chicago(2026, 10, 12, 10), incidents)

    assert note.splitlines()[1:] == [
        "- INC-1 P1 Login fails for some customers (open since Mon 09:00)",
        "- INC-2 P1 Login fails for some customers (open since Tue 14:00)",
        "- INC-3 P2 Login fails for some customers (open since Mon 11:00)",
        "- INC-4 P3 Login fails for some customers (open since Mon 08:00)",
    ]


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (28, "Handoff emea - Sat 28 Mar 17:00 WET\n- INC-4821 P2 Login fails for some customers (open since Sat 13:30)"),
        (30, "Handoff emea - Mon 30 Mar 18:00 WEST\n- INC-4821 P2 Login fails for some customers (open since Mon 14:30)"),
    ],
)
def test_handoff_note_uses_rotation_time_zone_across_daylight_saving(day, expected):
    incident = make_incident(
        service=make_service(rotation="emea"),
        opened_at=chicago(2026, 3, day, 8, 30),
    )

    note = handoff_note("emea", chicago(2026, 3, day, 12), [incident])

    assert note == expected
