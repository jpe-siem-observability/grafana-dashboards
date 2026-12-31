"""Server errors behind the proxy and slow calls to tracker clerks."""

import json

from conftest import ALERTING, load_provisioning


def test_the_two_rules_differ_only_in_service():
    storage, others = load_provisioning("service-server-errors.yml")["groups"][0]["rules"]
    expressions = [rule["data"][0]["model"]["expr"] for rule in (storage, others)]
    assert expressions[0].replace('service="s3@file"', 'service!="s3@file"') == expressions[1]
    assert storage["labels"]["severity"] == "alert"
    assert others["labels"]["severity"] == "alert"


def test_a_few_mcp_timeouts_fire_without_a_share_of_all_answers():
    (rule,) = load_provisioning("service-server-errors.yml")["groups"][1]["rules"]
    query, threshold = (step["model"] for step in rule["data"])
    assert 'service=~"mcp-.*", code="504"' in query["expr"]
    assert "/" not in query["expr"]
    assert threshold["conditions"][0]["evaluator"] == {"type": "gte", "params": [3]}


def test_slow_clerk_call_alert_counts_calls_above_the_highest_bucket_and_links_its_panel():
    groups = load_provisioning("service-server-errors.yml")["groups"]
    (rule,) = next(group for group in groups if group["name"] == "clerk-calls-slow")["rules"]
    expr = rule["data"][0]["model"]["expr"]
    assert '_count{protocol="a2a"}' in expr and '_bucket{protocol="a2a", le="80.0"}' in expr
    assert rule["data"][1]["model"]["conditions"][0]["evaluator"] == {"type": "gte", "params": [1]}
    dashboard = json.loads((ALERTING.parents[1] / "dashboards" / "hermes-fleet.json").read_text())
    panels = {str(panel["id"]): panel for panel in dashboard["panels"]}
    assert rule["annotations"]["__dashboardUid__"] == dashboard["uid"]
    assert "80 Seconds" in panels[rule["annotations"]["__panelId__"]]["title"]
