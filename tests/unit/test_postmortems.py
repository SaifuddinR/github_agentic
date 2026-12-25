from incidentdesk.models import Postmortem
from incidentdesk.postmortems import missing_sections


def test_complete_postmortem_has_no_missing_sections():
    postmortem = Postmortem(
        summary="Service was unavailable",
        impact="Requests failed",
        root_cause="A configuration error",
        actions=["Correct the configuration"],
    )

    assert missing_sections(postmortem) == []


def test_draft_without_root_cause_reports_it_missing():
    postmortem = Postmortem(
        summary="Service was unavailable",
        impact="Requests failed",
        root_cause=None,
        actions=["Investigate the cause"],
    )

    assert missing_sections(postmortem) == ["root_cause"]


def test_empty_postmortem_reports_all_sections_in_order():
    postmortem = Postmortem(summary="", impact="", root_cause=None, actions=[])

    assert missing_sections(postmortem) == ["summary", "impact", "root_cause", "actions"]
