"""Validate the generic cAdvisor container health alerts."""

from conftest import dashboard_uids, load_provisioning


RULES = {
    "container-restart-loop": (
        'changes(container_start_time_seconds{name!=""}[15m]) > 3',
        "0m",
    ),
    "container-unhealthy": (
        'container_health_state{name!=""} == 0',
        "5m",
    ),
    "container-disappeared": (
        'max by (instance, name) (container_last_seen{name!=""} offset 10m) '
        'unless on (instance, name) '
        'max by (instance, name) (container_last_seen{name!=""})',
        "1m",
    ),
}


def test_rules_use_only_the_requested_cadvisor_metrics_and_durations():
    provisioning = load_provisioning("container-health.yml")
    groups = provisioning["groups"]
    assert len(groups) == 1
    rules = {rule["uid"]: rule for rule in groups[0]["rules"]}
    assert set(rules) == set(RULES)

    for uid, (expected_expr, expected_for) in RULES.items():
        rule = rules[uid]
        query = rule["data"][0]
        assert query["refId"] == "A"
        assert query["datasourceUid"] == "victoriametrics"
        assert " ".join(query["model"]["expr"].split()) == expected_expr
        assert rule["for"] == expected_for
        assert rule["labels"] == {"severity": "critical"}


def test_rules_route_to_critical_slack_and_have_one_bounded_dashboard_link():
    provisioning = load_provisioning("container-health.yml")
    rules = provisioning["groups"][0]["rules"]
    provisioned_dashboard_uids = dashboard_uids()

    for rule in rules:
        annotations = rule["annotations"]
        assert annotations["__dashboardUid__"] in provisioned_dashboard_uids
        assert annotations["__dashboardUid__"] == "telemetry-health"
        assert annotations["__panelId__"] == "1"
        assert set(annotations) == {"summary", "__dashboardUid__", "__panelId__"}

        summary = annotations["summary"]
        assert "{{ $labels.name }}" in summary
        assert "{{ $labels.instance }}" in summary
        assert "\n" not in summary
        rendered = summary.replace("{{ $labels.name }}", "container-" + "n" * 256)
        rendered = rendered.replace("{{ $labels.instance }}", "instance-" + "i" * 256)
        assert len(rendered) <= 800
