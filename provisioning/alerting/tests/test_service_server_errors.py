"""Server errors behind the proxy: one rule for storage and one for every other service, with no gap between them."""

from conftest import load_provisioning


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
