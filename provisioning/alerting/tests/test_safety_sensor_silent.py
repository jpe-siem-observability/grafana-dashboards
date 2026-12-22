"""Validate the silent safety sensor alert provisioning."""

from conftest import load_provisioning


def test_warns_after_a_day_without_a_reading():
    (group,) = load_provisioning("safety-sensor-silent.yml")["groups"]
    (rule,) = group["rules"]
    query, evaluation = rule["data"]
    assert query["model"]["expr"].count("[24h]") == 3
    assert "absent_over_time(homeassistant_entity_available[24h])" in query["model"]["expr"]
    assert evaluation["model"]["conditions"][0]["evaluator"] == {"type": "gt", "params": [0]}
    assert (rule["noDataState"], rule["labels"]["severity"]) == ("OK", "warning")
