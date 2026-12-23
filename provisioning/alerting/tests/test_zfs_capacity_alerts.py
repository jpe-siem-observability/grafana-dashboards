"""ZFS quota and replica freshness alerts aggregate by their underlying cause."""

from conftest import ALERTING, load_provisioning


QUOTA_UID = "zfs-quota-tree-near-full"
REPLICA_UID = "zfs-replica-copies-stale"


def _rules_by_uid():
    rules_by_uid = {}
    for path in sorted(ALERTING.glob("*.yml")):
        for group in load_provisioning(path.name).get("groups", []):
            for rule in group.get("rules", []):
                rules_by_uid.setdefault(rule["uid"], []).append(rule)
    return rules_by_uid


def _unique_rule(uid):
    matches = _rules_by_uid().get(uid, [])
    assert len(matches) == 1, f"Expected exactly one rule with uid {uid}, got {len(matches)}"
    return matches[0]


def test_quota_alert_is_critical_once_a_day_and_the_replica_alert_a_warning():
    assert _unique_rule(QUOTA_UID)["labels"] == {"severity": "critical", "repeat": "24h"}
    assert _unique_rule(REPLICA_UID)["labels"]["severity"] == "warning"


def test_quota_alert_fires_above_90_percent_of_the_datasets_own_quota():
    query, threshold = _unique_rule(QUOTA_UID)["data"]
    quota_expr = query["model"]["expr"]

    assert quota_expr.startswith("zfs_dataset_used_bytes{")
    assert "zfs_dataset_quota_bytes" in quota_expr
    assert threshold["model"]["conditions"][0]["evaluator"] == {"type": "gt", "params": [0.9]}
    assert 'name!~".*@.*"' in quota_expr
    assert "node_filesystem_" not in quota_expr


def test_replica_alert_checks_replica_snapshot_age_by_source():
    replica_expr = _unique_rule(REPLICA_UID)["data"][0]["model"]["expr"]

    assert "(bulk|backup)/replica/" in replica_expr
    assert "26*3600" in replica_expr
    assert "node_filesystem_" not in replica_expr
