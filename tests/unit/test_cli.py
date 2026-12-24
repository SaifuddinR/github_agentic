import pytest

from incidentdesk.cli import main


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])

    assert exc.value.code == 0
    assert capsys.readouterr().out == "incidentdesk 1.4.0\n"
