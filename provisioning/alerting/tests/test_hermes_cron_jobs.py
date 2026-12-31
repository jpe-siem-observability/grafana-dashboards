"""Validate the Hermes cron alert and its dashboard link."""

import json

from conftest import ALERTING, load_provisioning


def test_hermes_cron_no_success_alert_links_to_failing_jobs_panel():
    document = load_provisioning("hermes-cron-jobs.yml")
    group = next(group for group in document["groups"] if group["name"] == "hermes-cron-jobs")
    assert group["name"] == "hermes-cron-jobs"
    assert group["interval"] == "5m"
    (rule,) = group["rules"]

    assert rule["uid"] == "hermes-cron-no-success"
    annotations = rule["annotations"]
    assert annotations["__dashboardUid__"] == "hermes-cron-jobs"
    assert annotations["__panelId__"] == "4"
    expr = rule["data"][0]["model"]["expr"]
    # Outcome copies race between log sources, so joins key on host and job, never the full agent label.
    assert "unless on (host, job)" in expr
    assert "* on (job) group_left (job_name)" in expr
    assert 'outcome=~"failed|timed_out_.*"' in expr
    assert 'outcome="completed"' in expr


def test_weekly_rule_compares_both_weeks_and_links_to_the_run_outcomes_panel():
    groups = load_provisioning("hermes-cron-jobs.yml")["groups"]
    group = next(group for group in groups if group["name"] == "hermes-cron-weekly-failures")
    (rule,) = group["rules"]
    current, previous, change = (step["model"] for step in rule["data"])

    count = 'count_over_time(hermes_cron_run_outcome{outcome=~"failed|timed_out_.*"}[7d]'
    assert count + ")" in current["expr"]
    assert count + " offset 7d)" in previous["expr"]
    for step in (current, previous):
        assert "count_over_time(hermes_cron_run_outcome[14d])) * 0" in step["expr"]
    assert change["expression"] == "($A - $B) >= 3"

    dashboard = json.loads((ALERTING.parents[1] / "dashboards" / "hermes-cron-jobs.json").read_text())
    panels = {str(panel["id"]): panel for panel in dashboard["panels"]}
    assert rule["annotations"]["__dashboardUid__"] == dashboard["uid"]
    assert "Run outcomes" in panels[rule["annotations"]["__panelId__"]]["title"]
