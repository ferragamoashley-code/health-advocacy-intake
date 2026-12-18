"""Node 3: extract core facts."""

import pytest

from intake.extract import extract_core_facts


def fact(value, status="stated", quote="words"):
    return {"value": value, "quote": quote, "status": status}


def test_typical_facts_and_narrative(fake_client, schema, settings):
    client = fake_client({"client_name": fact("Dana Whitlock"), "narrative": "A denial."})
    facts, narrative = extract_core_facts("text", "2026-11-04", schema, settings, client)
    assert facts["client_name"] == {"value": "Dana Whitlock", "quote": "words",
                                    "status": "stated", "source": "ai"}
    assert narrative == "A denial."
    assert "call_date" not in facts and "narrative" not in facts


def test_prompt_has_transcript_and_call_date(fake_client, schema, settings):
    client = fake_client({})
    extract_core_facts("my wheelchair", "2026-11-04", schema, settings, client)
    prompt = client.requests[0]["messages"][0]["content"]
    assert "my wheelchair" in prompt and "2026-11-04" in prompt


def test_edge_field_not_returned_is_not_discussed(fake_client, schema, settings):
    facts, _ = extract_core_facts("t", "2026-11-04", schema, settings, fake_client({}))
    assert facts["plan_name"]["value"] is None
    assert facts["plan_name"]["status"] == "not_discussed"


def test_edge_unknown_and_declined_use_schema_values(fake_client, schema, settings):
    client = fake_client({"care_gap": fact(None, "client_unknown"),
                          "race": fact(None, "declined")})
    facts, _ = extract_core_facts("t", "2026-11-04", schema, settings, client)
    assert facts["care_gap"]["value"] == "unknown"
    assert facts["race"]["value"] == "Declined"


def test_invalid_status_drops_value_and_extra_field(fake_client, schema, settings):
    client = fake_client({"plan_name": fact("A Plan", "made_up"), "favorite_color": fact("red")})
    facts, _ = extract_core_facts("t", "2026-11-04", schema, settings, client)
    assert facts["plan_name"]["value"] is None
    assert "favorite_color" not in facts


def test_invalid_text_reply_retried_once(fake_client, schema, settings):
    client = fake_client(None, {"client_name": fact("Dana")})
    facts, _ = extract_core_facts("t", "2026-11-04", schema, settings, client)
    assert facts["client_name"]["value"] == "Dana" and len(client.requests) == 2


def test_invalid_two_text_replies_raise(fake_client, schema, settings):
    with pytest.raises(RuntimeError):
        extract_core_facts("t", "2026-11-04", schema, settings, fake_client(None, None))
