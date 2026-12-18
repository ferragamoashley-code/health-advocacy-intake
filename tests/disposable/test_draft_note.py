"""Node 8: draft the case note."""

import pytest

from intake.draft_note import draft_note

REPLY = {"issue_summary": "A summary.", "next_steps": ["Call the plan."]}
FACTS = {"client_name": {"value": "Dana Whitlock"}, "plan_name": {"value": None},
         "zip_code": {"value": "11201"}}


def test_typical_sections_filled(fake_client, settings):
    note = draft_note(FACTS, "A narrative.", ["appeal"], ["plan_name"], ["care_gap"],
                      settings, fake_client(REPLY))
    for text in ("Client: Dana Whitlock", "Appeal", "A summary.", "- Zip code: 11201",
                 "- plan name", "immediate risk", "- Call the plan."):
        assert text in note
    assert "{" not in note


def test_edge_nothing_missing_or_urgent(fake_client, settings):
    note = draft_note({}, "", [], [], [], settings, fake_client(REPLY))
    assert note.count("- None") == 3      # key facts, missing information, urgency
    assert "Client: —" in note


def test_edge_blank_facts_are_not_sent(fake_client, settings):
    client = fake_client(REPLY)
    draft_note(FACTS, "A narrative.", ["appeal"], [], [], settings, client)
    prompt = client.requests[0]["messages"][0]["content"]
    assert "zip_code: 11201" in prompt and "plan_name" not in prompt


def test_invalid_reply_raises(fake_client, settings):
    with pytest.raises(RuntimeError):
        draft_note(FACTS, "", ["appeal"], [], [], settings, fake_client(None, None))
