"""The overdue-backup alert covers every scraped database host, once a day."""

from conftest import load_provisioning


def test_overdue_backup_alert_fires_after_36_hours_or_without_a_measurement():
    (group,) = load_provisioning("pgbackrest-backup-age.yml")["groups"]
    (rule,) = [r for r in group["rules"] if r["uid"] == "pgbackrest-newest-backup-overdue"]
    expr = " ".join(rule["data"][0]["model"]["expr"].split())

    assert expr == (
        "min by (guest) (pgbackrest_backup_since_last_completion_seconds) > bool 129600 "
        'or max by (guest) (up{job="pgbackrest_exporter"}) == bool 0'
    )
    assert rule["labels"] == {"severity": "critical", "repeat": "24h"}
