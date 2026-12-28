"""Every alert rule has one of three levels, and a rule on a protected subject is never only information."""

import re

import pytest

from conftest import ALERTING, load_provisioning

LEVELS = {"critical", "alert", "info"}
NEVER_INFO = re.compile(r"back-?up|pgbackrest|replica|zfs|openbao|rotation|safety", re.IGNORECASE)
RULES = [
    (path.stem, rule)
    for path in sorted(ALERTING.glob("*.yml"))
    for group in (load_provisioning(path.name).get("groups") or [])
    for rule in group["rules"]
]


@pytest.mark.parametrize("name,rule", RULES, ids=[rule["uid"] for _, rule in RULES])
def test_each_rule_has_one_level_and_protected_subjects_are_never_info(name, rule):
    level = (rule.get("labels") or {}).get("severity")
    assert level in LEVELS, rule["uid"]
    if NEVER_INFO.search(f"{name} {rule['uid']} {rule['title']}"):
        assert level != "info", rule["uid"]
