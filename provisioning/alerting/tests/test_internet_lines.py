"""The internet line alerts: a line is down, the internet was away, the data is missing."""

from conftest import load_provisioning


def _rules():
    (group,) = load_provisioning("internet-lines.yml")["groups"]
    return {rule["uid"]: rule for rule in group["rules"]}


def _expr(rule):
    return " ".join(rule["data"][0]["model"]["expr"].split())


def test_a_line_is_down_when_all_its_targets_are_silent_for_ten_minutes():
    rule = _rules()["internet-line-down"]
    assert _expr(rule).startswith(
        "max by (wan_networkgroup) "
        '(unpoller_device_wan_monitor_availability_percent{wan_networkgroup=~"WAN|WAN2"})'
    )
    assert rule["data"][-1]["model"]["conditions"][0]["evaluator"] == {"type": "lt", "params": [1]}
    assert rule["for"] == "10m"


def test_an_outage_fires_only_after_the_internet_is_back():
    """The message cannot leave earlier, and a cleared alert is never sent."""
    outage, answered = _expr(_rules()["internet-was-away"]).split(" and ")
    assert "[1m])) == bool 0)[30m:15s]" in outage
    assert answered == 'max(probe_success{job="blackbox_icmp", instance=~"1.1.1.1|8.8.8.8"}) == 1'


def test_every_series_the_rules_read_is_watched_for_missing_data():
    expr = _expr(_rules()["internet-lines-no-data"])
    for series in (
        'unpoller_device_wan_monitor_availability_percent{wan_networkgroup="WAN"}',
        'unpoller_device_wan_monitor_availability_percent{wan_networkgroup="WAN2"}',
        'unpoller_wan_failover_priority{wan_networkgroup="WAN"}',
        'unpoller_wan_failover_priority{wan_networkgroup="WAN2"}',
        'probe_success{job="blackbox_icmp", instance="1.1.1.1"}',
        'probe_success{job="blackbox_icmp", instance="8.8.8.8"}',
    ):
        assert f"absent_over_time({series}[15m])" in expr


def test_a_missing_line_is_an_alert_and_a_returned_one_info():
    assert {uid: rule["labels"] for uid, rule in _rules().items()} == {
        "internet-line-down": {"severity": "alert"},
        "internet-was-away": {"severity": "info"},
        "internet-lines-no-data": {"severity": "alert"},
    }
