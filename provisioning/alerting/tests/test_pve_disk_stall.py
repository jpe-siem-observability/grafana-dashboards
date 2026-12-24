"""Validate the PVE disk stall alert provisioning."""

import json

from conftest import ALERTING, load_provisioning


def test_warns_when_a_pve_host_stays_stalled_on_disk():
    (group,) = load_provisioning("pve-disk-stall.yml")["groups"]
    (rule,) = group["rules"]
    query, evaluation = rule["data"]
    assert rule["uid"] == "pve-host-disk-stall-high"
    assert query["model"]["expr"] == 'rate(node_pressure_io_stalled_seconds_total{job="pve_node_exporter"}[30m])'
    assert evaluation["model"]["conditions"][0]["evaluator"] == {"type": "gt", "params": [0.4]}
    assert (rule["for"], rule["labels"]["severity"]) == ("30m", "warning")


def test_links_the_panel_that_plots_the_stalled_share():
    (rule,) = load_provisioning("pve-disk-stall.yml")["groups"][0]["rules"]
    link = rule["annotations"]
    dashboard = json.loads(next((ALERTING.parents[1] / "dashboards").glob(f"*/{link['__dashboardUid__']}.json")).read_text())
    panel = next(panel for panel in dashboard["panels"] if panel["id"] == int(link["__panelId__"]))
    assert any("node_pressure_io_stalled_seconds_total" in target["expr"] for target in panel["targets"])
