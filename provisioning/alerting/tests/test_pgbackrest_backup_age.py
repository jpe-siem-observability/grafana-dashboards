"""An old backup and a backup age nobody measures are two alerts, each once a day."""

import pytest
from conftest import load_provisioning


@pytest.mark.parametrize(
    ("uid", "expected"),
    [
        (
            "pgbackrest-newest-backup-overdue",
            "min by (guest, repo_key) (pgbackrest_backup_repo_since_last_completion_seconds) > bool 129600",
        ),
        ("pgbackrest-backup-not-measured", 'max by (guest) (up{job="pgbackrest_exporter"}) == bool 0'),
    ],
)
def test_backup_age_alert(uid, expected):
    (group,) = load_provisioning("pgbackrest-backup-age.yml")["groups"]
    (rule,) = [r for r in group["rules"] if r["uid"] == uid]

    assert " ".join(rule["data"][0]["model"]["expr"].split()) == expected
    assert rule["labels"] == {"severity": "critical", "repeat": "24h"}
