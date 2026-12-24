"""Validate the home safety alert provisioning."""

import re

from conftest import load_provisioning


def test_every_home_alarm_is_also_watched_for_missing_readings():
    (group,) = load_provisioning("home-safety.yml")["groups"]
    alarm, missing = group["rules"]
    watched = re.search(r"home_\((.+)\)_alarm", alarm["data"][0]["model"]["expr"]).group(1).split("|")
    arms = re.findall(
        r'absent_over_time\(homeassistant_binary_sensor_state\{entity="binary_sensor\.home_(\w+)_alarm"\}\[4h\]\)',
        missing["data"][0]["model"]["expr"],
    )
    assert arms == watched
    assert missing["labels"] == {"severity": "critical", "repeat": "24h"}
