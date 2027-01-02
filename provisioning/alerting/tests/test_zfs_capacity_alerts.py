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


def test_quota_alert_repeats_once_a_day_and_both_are_alerts():
    assert _unique_rule(QUOTA_UID)["labels"] == {"severity": "alert", "repeat": "24h"}
    assert _unique_rule(REPLICA_UID)["labels"]["severity"] == "alert"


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


def test_guest_copy_alert_judges_the_newest_copy_of_living_guests():
    query, threshold = _unique_rule("guest-copy-stale")["data"]
    expr = query["model"]["expr"]

    assert "max by (vmid)" in expr
    assert "last_over_time(pbs_snapshot_vm_last_timestamp[12h])" in expr and "pve_replication_last_sync_timestamp_seconds" in expr
    assert 'pve_guest_info{template="0"}' in expr and "(pve_up == 1)" in expr
    assert "unless on (id) pve_not_backed_up_info" in expr
    assert expr.endswith("or guests * 0)) and on () (max_over_time(pbs_up[12h]) == 1)")
    assert threshold["model"]["conditions"][0]["evaluator"] == {"type": "gt", "params": [54 * 3600]}


def test_not_measured_alert_fires_when_the_copy_alert_judges_no_guest():
    expr = _unique_rule("guest-copy-not-measured")["data"][0]["model"]["expr"]

    assert expr == "(max(max_over_time(pbs_up[12h])) or vector(0)) == bool 0"
