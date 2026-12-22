"""Validate the refused router key alert provisioning."""

from conftest import load_provisioning


def test_warns_per_key_and_model_after_ten_refusals_in_an_hour():
    (group,) = load_provisioning("router-key-refused.yml")["groups"]
    (rule,) = group["rules"]
    query, evaluation = rule["data"]
    assert query["model"]["expr"] == (
        "sum by (api_key_alias, requested_model) "
        '(increase(litellm_proxy_failed_requests_metric_total{exception_status="403"}[1h]))'
    )
    assert evaluation["model"]["conditions"][0]["evaluator"] == {"type": "gt", "params": [9]}
    assert (rule["noDataState"], rule["labels"]["severity"]) == ("OK", "warning")
