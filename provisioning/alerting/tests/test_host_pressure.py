import re

import pytest

from conftest import load_provisioning


RULES = [
    ("host-memory-low", "lt", 0.05, "5m", "OK"),
    ("host-memory-pressure", "gt", 0.2, "5m", "OK"),
    ("mac-memory-critical", "gte", 2, "5m", "OK"),
    ("host-cpu-pressure", "gt", 0.6, "15m", "OK"),
    ("mac-cpu-load-critical", "gt", 64, "15m", "OK"),
    ("host-disk-low", "lt", 0.05, "15m", "OK"),
    ("mac-cpu-hot", "gt", 100, "5m", "OK"),
    ("gpu-hot", "gt", 88, "5m", "OK"),
    ("host-unit-failed", "gt", 0, "5m", "OK"),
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


def test_disk_rule_skips_pool_and_atop_mounts():
    (group,) = load_provisioning("host-pressure.yml")["groups"]
    rule = next(rule for rule in group["rules"] if rule["uid"] == "host-disk-low")
    expr = rule["data"][0]["model"]["expr"]

    # The metrics store anchors every pattern, so the exclusion must match the whole mount path.
    excluded = re.search(r'mountpoint!~"([^"]+)"', expr).group(1)
    for path in ("/bulk", "/bulk/replica/a", "/rpool/data", "/var/log/atop"):
        assert re.fullmatch(excluded, path)
    for path in ("/", "/var/lib/docker", "/bulky"):
        assert not re.fullmatch(excluded, path)
