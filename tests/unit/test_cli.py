import pytest

from incidentdesk.cli import main
from incidentdesk.models import Subscription


def test_version_flag_prints_version_and_exits(capsys):
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])

    assert exc_info.value.code == 0
    assert capsys.readouterr().out == "incidentdesk 1.4.0\n"


def test_create_subscription_table_only_creates_missing_table(monkeypatch):
    database_engine = object()
    create_calls = []

    monkeypatch.setattr("incidentdesk.db.engine", lambda: database_engine)
    monkeypatch.setattr(
        Subscription.__table__,
        "create",
        lambda bind, checkfirst: create_calls.append((bind, checkfirst)),
    )

    main(["create-subscription-table"])

    assert create_calls == [(database_engine, True)]
