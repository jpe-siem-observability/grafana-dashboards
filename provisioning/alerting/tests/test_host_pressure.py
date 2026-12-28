import pytest

from conftest import load_provisioning


RULES = [
    ("host-memory-low", "lt", 0.05, "5m", "OK"),
    ("host-memory-pressure", "gt", 0.2, "5m", "OK"),
    ("mac-memory-critical", "gte", 4, "5m", "OK"),
    ("host-cpu-pressure", "gt", 0.6, "15m", "OK"),
    ("mac-cpu-load-critical", "gt", 64, "15m", "OK"),
    ("host-disk-low", "lt", 0.05, "15m", "OK"),
    ("mac-cpu-hot", "gt", 100, "5m", "OK"),
    ("gpu-hot", "gt", 88, "5m", "OK"),
    ("host-no-readings", "eq", 0, "30m", "Alerting"),
]


@pytest.mark.parametrize(("uid", "operator", "limit", "for_duration", "no_data_state"), RULES)
def test_limits_durations_and_no_data_state(uid, operator, limit, for_duration, no_data_state):
    (group,) = load_provisioning("host-pressure.yml")["groups"]
    rule = next(rule for rule in group["rules"] if rule["uid"] == uid)
    (query, evaluation) = rule["data"]

    assert query["model"]["instant"] is True
    assert evaluation["model"]["conditions"][0]["evaluator"] == {
        "type": operator,
        "params": [limit],
    }
    assert (rule["for"], rule["noDataState"]) == (for_duration, no_data_state)


def test_disk_rule_skips_pool_and_atop_mounts_and_alerts_once_per_machine():
    (group,) = load_provisioning("host-pressure.yml")["groups"]
    rule = next(rule for rule in group["rules"] if rule["uid"] == "host-disk-low")
    expr = rule["data"][0]["model"]["expr"]

    assert 'fstype=~"^(ext4|xfs|zfs|btrfs)$"' in expr
    assert 'mountpoint!~"^/(bulk|rpool)(/|$)|^/var/log/atop(/|$)"' in expr
    assert "bottomk(1," in expr
    assert ") by (nodename, guest, instance) < 0.05" in expr
