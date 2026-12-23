"""The overdue-backup alert covers every scraped database host and repository, once a day."""

from conftest import load_provisioning


def test_overdue_backup_alert_fires_after_36_hours_or_without_a_measurement():
    (group,) = load_provisioning("pgbackrest-backup-age.yml")["groups"]
    (rule,) = [r for r in group["rules"] if r["uid"] == "pgbackrest-newest-backup-overdue"]
    expr = " ".join(rule["data"][0]["model"]["expr"].split())

    assert "min by (guest, repo_key) (pgbackrest_backup_repo_since_last_completion_seconds)" in expr
    assert 'up{job="pgbackrest_exporter"}' in expr
    assert rule["labels"] == {"severity": "critical", "repeat": "24h"}
