from app.engine import rule_mappings


def test_rule_mapping():
    fields = [{
        "field_id": "f1",
        "labels": ["First Name"],
        "placeholder": "",
        "aria_label": "",
        "name": "givenName",
        "id": "firstName",
        "autocomplete": "given-name",
    }]
    rules = [{"profile_key": "first_name", "patterns": ["first name", "given name"]}]
    assert rule_mappings(fields, rules) == {"f1": "first_name"}


def test_conflicting_rules_are_not_applied():
    fields = [{
        "field_id": "f1",
        "labels": ["Name"],
        "placeholder": "",
        "aria_label": "",
        "name": "",
        "id": "",
        "autocomplete": "",
    }]
    rules = [
        {"profile_key": "first_name", "patterns": ["name"]},
        {"profile_key": "last_name", "patterns": ["name"]},
    ]
    assert rule_mappings(fields, rules) == {}
