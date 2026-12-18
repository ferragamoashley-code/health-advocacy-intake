"""Node 5: extract category-specific facts."""

import pytest

from intake.extract import extract_category_facts


def run(categories, client, schema, settings):
    return extract_category_facts("t", "2026-11-04", categories, schema, settings, client)


def test_typical_appeal_fields_only(fake_client, schema, settings):
    client = fake_client({"appeal_due_date": {"value": "2026-11-16", "quote": "q",
                                              "status": "stated"}})
    facts = run(["appeal"], client, schema, settings)
    assert facts["appeal_due_date"]["value"] == "2026-11-16"
    assert set(facts) == set(schema["categories"]["appeal"])


def test_edge_two_categories_combine_fields(fake_client, schema, settings):
    facts = run(["appeal", "billing"], fake_client({}), schema, settings)
    cats = schema["categories"]
    assert set(facts) == set(cats["appeal"]) | set(cats["billing"])


def test_edge_no_categories_skips_claude(fake_client, schema, settings):
    client = fake_client()
    assert run([], client, schema, settings) == {}
    assert client.requests == []


def test_invalid_category_raises(fake_client, schema, settings):
    with pytest.raises(KeyError):
        run(["housing"], fake_client({}), schema, settings)
