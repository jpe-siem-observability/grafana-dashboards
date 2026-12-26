"""Validate the Claude cache-waste alert rules and their token limits."""

import json
from pathlib import Path

import pytest

from conftest import load_provisioning


ALERT_FILE = "claude-cache-waste.yml"
DASHBOARD = (
    Path(__file__).resolve().parents[3]
    / "dashboards"
    / "claude-cache-economics.json"
)
RULE_LIMITS = {
    "claude-cache-waste-compacted-under-10m": ("compacted_under_10m", 2_000_000),
    "claude-cache-waste-expired-over-1h": ("expired_over_1h", 10_000_000),
    "claude-cache-waste-prefix-changed": ("prefix_changed", 2_000_000),
}
RECOMMENDATIONS = {
    "compacted_under_10m": "Start a fresh session from a state file, or raise the compaction window",
    "expired_over_1h": "Write a state file before a long pause and start fresh",
    "prefix_changed": "Keep model, effort and tools fixed during a session",
}


@pytest.fixture(scope="module")
def rules():
    document = load_provisioning(ALERT_FILE)
    assert len(document["groups"]) == 1
    group = document["groups"][0]
    assert group["name"] == "claude-cache-waste"
    return {rule["uid"]: rule for rule in group["rules"]}


def assert_limit(rule, reason, limit, tokens, fires):
    query, condition = rule["data"]
    assert query["datasourceUid"] == "victoriametrics"
    assert query["relativeTimeRange"] == {"from": 86400, "to": 0}
    assert query["model"]["expr"] == (
        f'sum(increase(claude_jsonl_cache_waste_tokens_total{{reason="{reason}"}}[24h]))'
    )
    assert query["model"]["instant"] is True
    assert condition["datasourceUid"] == "__expr__"
    assert condition["model"]["type"] == "math"
    assert condition["model"]["expression"] == f"$A > {limit}"
    assert rule["condition"] == "B"
    assert rule["for"] == "30m"
    assert rule["noDataState"] == "OK"
    assert (tokens > limit) is fires


@pytest.mark.parametrize("tokens, fires", [(1_999_999, False), (2_000_001, True)])
def test_compacted_under_10m_limit(rules, tokens, fires):
    assert_limit(
        rules["claude-cache-waste-compacted-under-10m"],
        "compacted_under_10m",
        2_000_000,
        tokens,
        fires,
    )


@pytest.mark.parametrize("tokens, fires", [(9_999_999, False), (10_000_001, True)])
def test_expired_over_1h_limit(rules, tokens, fires):
    assert_limit(
        rules["claude-cache-waste-expired-over-1h"],
        "expired_over_1h",
        10_000_000,
        tokens,
        fires,
    )


@pytest.mark.parametrize("tokens, fires", [(1_999_999, False), (2_000_001, True)])
def test_prefix_changed_limit(rules, tokens, fires):
    assert_limit(
        rules["claude-cache-waste-prefix-changed"],
        "prefix_changed",
        2_000_000,
        tokens,
        fires,
    )


def test_rule_routing_summaries_and_repeat_policy(rules):
    assert set(rules) == set(RULE_LIMITS)
    for uid, (reason, _) in RULE_LIMITS.items():
        rule = rules[uid]
        assert rule["labels"] == {"severity": "warning", "ntfy": "true"}
        assert rule["execErrState"] == "Error"
        assert "{{ printf \"%.0f\" $values.A.Value }}" in rule["annotations"]["summary"]
        assert RECOMMENDATIONS[reason] in rule["annotations"]["summary"]
        assert rule["annotations"]["__dashboardUid__"] == "claude-subscription-burn"
        assert rule["annotations"]["__panelId__"] == "37"
    policy = load_provisioning("notification-policies.yml")["policies"][0]
    assert policy["repeat_interval"] == "24h"


def test_table_recommendation_mappings_match_alerts(rules):
    panels = json.loads(DASHBOARD.read_text())["panels"]
    panel = next(panel for panel in panels if panel["id"] == 16)
    expression = panel["targets"][0]["expr"]
    assert "label_replace(" in expression
    assert '"recommendation"' in expression
    values = panel["fieldConfig"]["overrides"][0]["properties"][0]["value"][0]["options"]
    assert {reason: mapping["text"] for reason, mapping in values.items()} == RECOMMENDATIONS
