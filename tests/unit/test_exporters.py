from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from incidentdesk.exporters.csv_export import incidents_csv
from incidentdesk.models import TimelineEvent
from incidentdesk.notify.chat import event_message, opened_message
from incidentdesk.notify.email import incident_email
from incidentdesk.reports.mttr import mttr_by_service
from tests.conftest import make_incident


def test_csv_has_a_header_and_local_times():
    lines = incidents_csv([make_incident()]).splitlines()
    assert lines[0] == "key,service,severity,priority,status,opened,resolved"
    assert lines[1] == "INC-4821,login-service,major,P2,open,2026-10-13 14:00,"


def test_outputs_preserve_local_and_utc_times_at_fall_transition():
    incident = make_incident(opened_at=datetime(2026, 11, 1, 6, 30, tzinfo=timezone.utc),
                             resolved_at=datetime(2026, 11, 1, 7, 30, tzinfo=timezone.utc))
    assert incidents_csv([incident]).splitlines()[1].endswith(",2026-11-01 01:30,2026-11-01 01:30")
    assert "Opened: 2026-11-01 01:30 CDT" in incident_email(incident, []).body
    assert "opened 06:30 UTC" in opened_message(incident, [])
    assert "at 07:30 UTC" in event_message(incident, TimelineEvent(at=incident.resolved_at, kind="resolved"))


def test_mttr_uses_elapsed_time_across_fall_transition():
    tz = ZoneInfo("America/Chicago")
    opened = datetime(2026, 11, 1, 1, 50, tzinfo=tz, fold=0)
    closed = datetime(2026, 11, 1, 1, 10, tzinfo=tz, fold=1)
    incident = make_incident(opened_at=opened, acknowledged_at=closed, resolved_at=closed)
    assert mttr_by_service([incident], opened) == {
        "login-service": {"mtta_minutes": 20.0, "mttr_minutes": 20.0}
    }


@pytest.mark.parametrize("field", ["opened_at", "acknowledged_at", "resolved_at"])
def test_mttr_rejects_naive_incident_timestamps(field):
    aware = datetime(2026, 10, 13, 19, tzinfo=timezone.utc)
    incident = make_incident(opened_at=aware, acknowledged_at=aware, resolved_at=aware)
    setattr(incident, field, aware.replace(tzinfo=None))
    with pytest.raises(TypeError):
        mttr_by_service([incident], aware)
