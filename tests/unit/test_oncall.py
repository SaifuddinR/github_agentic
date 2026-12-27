from datetime import datetime, timezone
from zoneinfo import ZoneInfo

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


def test_handoff_note_reports_when_there_are_no_open_incidents():
    incidents = [
        make_incident(key="INC-4822", status="resolved"),
        make_incident(key="INC-4823", service=make_service(rotation="emea")),
    ]

    note = handoff_note("amer", chicago(2026, 10, 12, 10, 0), incidents)

    assert note == "Handoff amer - Mon 12 Oct 10:00 CDT\nNo open incidents."


def test_handoff_note_sorts_open_incidents_by_priority_then_open_time():
    incidents = [
        make_incident(key="INC-P2-LATE", priority="P2", opened_at=chicago(2026, 10, 12, 9, 30)),
        make_incident(key="INC-P1-LATE", priority="P1", opened_at=chicago(2026, 10, 12, 9, 0)),
        make_incident(key="INC-P2-EARLY", priority="P2", opened_at=chicago(2026, 10, 12, 8, 0)),
        make_incident(key="INC-P1-EARLY", priority="P1", opened_at=chicago(2026, 10, 12, 7, 0)),
    ]

    note = handoff_note("amer", chicago(2026, 10, 12, 10, 0), incidents)

    assert note.splitlines() == [
        "Handoff amer - Mon 12 Oct 10:00 CDT",
        "- INC-P1-EARLY P1 Login fails for some customers (open since Mon 07:00)",
        "- INC-P1-LATE P1 Login fails for some customers (open since Mon 09:00)",
        "- INC-P2-EARLY P2 Login fails for some customers (open since Mon 08:00)",
        "- INC-P2-LATE P2 Login fails for some customers (open since Mon 09:30)",
    ]


def test_handoff_note_uses_rotation_time_zone_before_and_after_dst():
    cases = [
        (
            datetime(2026, 3, 29, 0, 30, tzinfo=timezone.utc),
            datetime(2026, 3, 28, 23, 45, tzinfo=timezone.utc),
            "Handoff emea - Sun 29 Mar 00:30 WET\n"
            "- INC-4821 P2 Login fails for some customers (open since Sat 23:45)",
        ),
        (
            datetime(2026, 3, 29, 1, 30, tzinfo=timezone.utc),
            datetime(2026, 3, 29, 1, 15, tzinfo=timezone.utc),
            "Handoff emea - Sun 29 Mar 02:30 WEST\n"
            "- INC-4821 P2 Login fails for some customers (open since Sun 02:15)",
        ),
    ]

    for at, opened_at, expected in cases:
        incident = make_incident(opened_at=opened_at, service=make_service(rotation="emea"))

        assert handoff_note("emea", at, [incident]) == expected
