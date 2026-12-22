"""Validate the workstation program start alert provisioning."""

from conftest import load_provisioning


def test_pages_when_the_workstation_starts_no_new_program():
    (group,) = load_provisioning("workstation-program-start.yml")["groups"]
    (rule,) = group["rules"]
    query, evaluation = rule["data"]
    assert query["model"]["expr"] == "time() - max(tlast_over_time(mac_program_start_ok[6h]))"
    assert evaluation["model"]["conditions"][0]["evaluator"] == {"type": "gt", "params": [90]}
    assert (group["interval"], rule["for"], rule["noDataState"]) == ("1m", "0s", "Alerting")
    assert rule["labels"]["severity"] == "critical"
