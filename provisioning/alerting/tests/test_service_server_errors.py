"""Server errors behind the proxy: storage is critical, every other service a warning, with no gap between them."""

from conftest import load_provisioning


def test_the_two_rules_differ_only_in_service_and_severity():
    storage, others = load_provisioning("service-server-errors.yml")["groups"][0]["rules"]
    expressions = [rule["data"][0]["model"]["expr"] for rule in (storage, others)]
    assert expressions[0].replace('service="s3@file"', 'service!="s3@file"') == expressions[1]
    assert storage["labels"]["severity"] == "critical"
    assert others["labels"]["severity"] == "warning"
