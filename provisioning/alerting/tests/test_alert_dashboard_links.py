"""Every provisioned alert rule must link a dashboard that exists in this repo."""

from conftest import ALERTING, dashboard_uids, load_provisioning


def test_every_rule_names_a_provisioned_dashboard_and_a_fixed_panel_number():
    """Grafana does not start when a panel annotation is anything but a number, a template included."""
    uids = dashboard_uids()
    unlinked = []
    for path in sorted(ALERTING.glob("*.yml")):
        for group in load_provisioning(path.name).get("groups", []):
            for rule in group.get("rules", []):
                annotations = rule.get("annotations") or {}
                link = annotations.get("__dashboardUid__") or ""
                panel = annotations.get("__panelId__", "0")
                if link not in uids or not panel.isdecimal():
                    unlinked.append(f"{path.name}: {rule['uid']} -> {link!r}, panel {panel!r}")
    assert not unlinked, (
        "Every alert rule needs a __dashboardUid__ naming a repo dashboard, and a numeric __panelId__ if any:\n"
        + "\n".join(unlinked)
    )
