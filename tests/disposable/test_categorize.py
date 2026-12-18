"""Node 4: categorize the case."""

from intake.extract import categorize


def reply(categories):
    return {"categories": categories, "rationale": "why", "quote": "words"}


def test_typical_category(fake_client, schema, settings):
    result = categorize("t", {}, schema, settings, fake_client(reply(["appeal"])))
    assert result == {"categories": ["appeal"], "rationale": "why", "quote": "words"}


def test_edge_several_are_sorted_and_deduplicated(fake_client, schema, settings):
    client = fake_client(reply(["billing", "appeal", "billing"]))
    assert categorize("t", {}, schema, settings, client)["categories"] == ["appeal", "billing"]


def test_edge_only_known_core_facts_are_sent(fake_client, schema, settings):
    client = fake_client(reply(["appeal"]))
    core = {"plan_type": {"value": "Medicaid"}, "email": {"value": None}}
    categorize("t", core, schema, settings, client)
    prompt = client.requests[0]["messages"][0]["content"]
    assert "- plan_type: Medicaid" in prompt and "- email" not in prompt


def test_invalid_category_is_dropped(fake_client, schema, settings):
    client = fake_client(reply(["housing", "appeal"]))
    assert categorize("t", {}, schema, settings, client)["categories"] == ["appeal"]
