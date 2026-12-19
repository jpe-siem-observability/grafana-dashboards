"""Validate the generic cAdvisor container health alerts."""

from conftest import dashboard_uids, load_provisioning


RULES = {
    "container-restart-loop": (
        'changes(container_start_time_seconds{name!="", container_label_com_docker_compose_project!=""}[15m]) > 3',
        "0m",
        "gt",
        [0.0],
    ),
    "container-unhealthy": (
        'container_health_state{name!="", container_label_com_docker_compose_project!=""} == 0',
        "5m",
        "lt",
        [1.0],
    ),
    "container-disappeared": (
        'max by (instance, name) (container_last_seen{name!="", container_label_com_docker_compose_project!=""} offset 10m) '
        'unless on (instance, name) '
        'max by (instance, name) (container_last_seen{name!="", container_label_com_docker_compose_project!=""})',
        "1m",
        "gt",
        [0.0],
    ),
}
SEVERITIES = {
    "container-restart-loop": "critical",
    "container-unhealthy": "critical",
    "container-disappeared": "warning",
}


def test_rules_use_only_the_requested_cadvisor_metrics_and_durations():
    provisioning = load_provisioning("container-health.yml")
    groups = provisioning["groups"]
    assert len(groups) == 1
    rules = {rule["uid"]: rule for rule in groups[0]["rules"]}
    assert set(rules) == set(RULES)

    for uid, (expected_expr, expected_for, evaluator, params) in RULES.items():
        rule = rules[uid]
        assert rule["condition"] == "B"
        query = rule["data"][0]
        assert query["refId"] == "A"
        assert query["datasourceUid"] == "victoriametrics"
        assert " ".join(query["model"]["expr"].split()) == expected_expr
        assert rule["for"] == expected_for
        assert rule["labels"] == {"severity": SEVERITIES[uid]}

        threshold = rule["data"][1]
        assert threshold["refId"] == "B"
        assert threshold["datasourceUid"] == "__expr__"
        assert threshold["model"]["type"] == "threshold"
        assert threshold["model"]["expression"] == "A"
        assert threshold["model"]["conditions"][0]["evaluator"] == {
            "type": evaluator,
            "params": params,
        }


def test_disappeared_rule_scopes_both_sides_to_compose_services_and_keeps_ten_minute_window():
    provisioning = load_provisioning("container-health.yml")
    rules = {rule["uid"]: rule for rule in provisioning["groups"][0]["rules"]}
    expr = rules["container-disappeared"]["data"][0]["model"]["expr"]

    assert expr.count('container_label_com_docker_compose_project!=""') == 2
    assert "offset 10m" in expr


def test_disappeared_rule_uses_warning_severity():
    provisioning = load_provisioning("container-health.yml")
    rules = {rule["uid"]: rule for rule in provisioning["groups"][0]["rules"]}

    assert rules["container-disappeared"]["labels"] == {"severity": "warning"}


def test_rules_have_one_bounded_dashboard_link():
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
