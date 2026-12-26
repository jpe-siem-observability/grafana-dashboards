"""Every critical alert inherits the policy route, at a bounded repeat.

Critical alerts repeat every 4 hours through notification-policies.yml. Other
severities inherit that file's daily default policy unless a rule explicitly
keeps the critical Slack route.
"""

import re

import pytest

from conftest import ALERTING, load_provisioning


CRITICAL_RECEIVER_PREFIX = "critical-slack"
CRITICAL_MIN_REPEAT_SECONDS = 4 * 3600
NONCRITICAL_MIN_REPEAT_SECONDS = 24 * 3600
HOURLY_REPORT_UID = "accelerator-duty-hourly"
NONCRITICAL_REPEAT_EXCEPTIONS = {HOURLY_REPORT_UID}
UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}


def seconds(duration):
    parts = re.findall(r"(\d+)([smhdw])", duration)
    assert parts and "".join(n + u for n, u in parts) == duration, duration
    return sum(int(n) * UNITS[u] for n, u in parts)


RULES = [
    (path.name, rule)
    for path in sorted(ALERTING.glob("*.yml"))
    for group in (load_provisioning(path.name).get("groups") or [])
    for rule in group["rules"]
]


def assert_noncritical_repeat_floor(rule):
    labels = rule.get("labels") or {}
    if rule["uid"] in NONCRITICAL_REPEAT_EXCEPTIONS:
        assert rule["uid"] == HOURLY_REPORT_UID
        assert labels.get("severity") == "warning"
        assert labels.get("repeat") == "1h"
        assert not rule.get("notification_settings")
        return

    repeat = labels.get("repeat")
    if repeat:
        assert seconds(repeat) >= NONCRITICAL_MIN_REPEAT_SECONDS, (
            f"{rule['uid']} repeats more often than daily"
        )


@pytest.mark.parametrize("filename,rule", RULES, ids=[r["uid"] for _, r in RULES])
def test_rule_routes_by_severity_with_a_repeat_floor(filename, rule):
    severity = (rule.get("labels") or {}).get("severity")
    settings = rule.get("notification_settings") or {}
    if severity != "critical":
        assert_noncritical_repeat_floor(rule)
        if settings.get("receiver") != "critical-slack":
            assert not settings, (
                f"{filename}: non-critical {rule['uid']} must inherit the daily default policy"
            )
            return
        assert settings["group_by"] == ["alertname", "grafana_folder"], rule["uid"]
        assert seconds(settings["repeat_interval"]) >= NONCRITICAL_MIN_REPEAT_SECONDS, (
            f"{filename}: non-critical {rule['uid']} repeats more often than daily"
        )
        return
    if not settings:
        return  # The default policy's critical route applies.
    assert settings["receiver"].startswith(CRITICAL_RECEIVER_PREFIX), rule["uid"]
    assert seconds(settings["repeat_interval"]) >= CRITICAL_MIN_REPEAT_SECONDS, (
        f"{filename}: {rule['uid']} repeats more often than every 4 hours"
    )


def test_noncritical_repeat_floor_rejects_a_planted_hourly_rule():
    planted_rule = {
        "uid": "planted-fast-noncritical-rule",
        "labels": {"severity": "warning", "repeat": "1h"},
    }

    with pytest.raises(AssertionError, match="repeats more often than daily"):
        assert_noncritical_repeat_floor(planted_rule)
