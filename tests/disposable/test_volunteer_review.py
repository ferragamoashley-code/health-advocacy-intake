"""Node 7: volunteer review rules, and the form in app.py with fixed replies."""

import pytest
from streamlit.testing.v1 import AppTest

from intake.config import ROOT
from intake.volunteer_review import (apply_review, is_category_change_pending,
                                     merge_reextracted)


def fact(value):
    return {"value": value, "quote": None, "status": "stated", "source": "ai"}


def test_typical_keep_edit_and_add():
    facts = apply_review({"a": fact("x"), "b": fact("x"), "c": fact(None)},
                         {"a": "x", "b": "y", "c": "z"})
    assert [(f["value"], f["source"]) for f in facts.values()] == [
        ("x", "ai"), ("y", "volunteer_edited"), ("z", "volunteer_added")]


def test_edge_rejected_fact_is_blank():
    out = apply_review({"a": fact("x")}, {"a": "x"}, rejected=["a"])["a"]
    assert out["value"] is None and out["source"] == "rejected"


def test_edge_spaces_count_as_blank():
    assert apply_review({"a": fact("x")}, {"a": "   "})["a"]["value"] is None


def test_category_change_pending_ignores_order():
    assert is_category_change_pending(["billing"], ["appeal"])
    assert not is_category_change_pending(["billing", "appeal"], ["appeal", "billing"])


def test_reextraction_keeps_core_and_filled_facts():
    old = {"client_name": fact("Dana"), "provider_name": fact("Dr. Lee"),
           "bill_amount": fact(None), "appeal_level": fact("1st level")}
    new = {"provider_name": fact("Other"), "bill_amount": fact(200)}
    values = {"client_name": "Dana", "provider_name": "Dr. Lee", "bill_amount": ""}
    merged, replaced = merge_reextracted(old, new, values, core_fields={"client_name"})
    assert {k: v["value"] for k, v in merged.items()} == {
        "client_name": "Dana", "provider_name": "Dr. Lee", "bill_amount": 200}
    assert replaced == ["bill_amount"]


def test_invalid_value_for_unknown_field_is_ignored():
    assert "zzz" not in apply_review({"a": fact("x")}, {"a": "x", "zzz": "1"})


# The form itself

@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("INTAKE_LLM", "stub")
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    at.sidebar.radio[0].set_value("Use a saved transcript").run()
    button(at, "Process").click().run()
    assert not at.exception
    return at


def button(at, label):
    return next(b for b in at.button if b.label == label)


def test_app_blocks_drafting_until_reextraction(app):
    approve = "Approve record and draft case note"
    assert not button(app, approve).disabled
    app.multiselect[0].set_value(["appeal", "eligibility"]).run()
    assert button(app, approve).disabled
    button(app, "Update category and re-extract facts").click().run()
    assert not app.exception and not button(app, approve).disabled


def test_app_restoring_category_clears_pending_change(app):
    app.multiselect[0].set_value(["billing"]).run()
    app.multiselect[0].set_value(["appeal"]).run()
    assert not button(app, "Approve record and draft case note").disabled


def test_app_missing_fields_do_not_block_drafting(app):
    assert any(w.value.startswith("Missing:") for w in app.warning)
    button(app, "Approve record and draft case note").click().run()
    assert not app.exception
    assert any("# Intake case note" in (t.value or "") for t in app.text_area)
