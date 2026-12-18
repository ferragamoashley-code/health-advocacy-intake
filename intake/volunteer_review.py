"""Node 7: volunteer review (the rules behind the review form in app.py).

app.py draws the form and run_workflow.py replays a saved session; both call
these functions, so the review rules live in one place.
"""


def is_category_change_pending(selected, current):
    """True when the selected categories differ from the ones already extracted."""
    return sorted(selected) != sorted(current)


def apply_review(facts_ai, values, rejected=()):
    """Return the facts as the volunteer left them.

    facts_ai: {field: fact} from nodes 3 and 5
    values:   {field: text} from the form; a field not listed is blank
    rejected: fields the volunteer rejected
    """
    out = {}
    for field, ai in facts_ai.items():
        text = str(values.get(field, "")).strip()
        ai_value = "" if ai["value"] is None else str(ai["value"])
        if field in rejected:
            source = "rejected"
        elif text != ai_value:
            source = "volunteer_added" if ai_value == "" else "volunteer_edited"
        else:
            source = "ai"
        value = None if field in rejected or text == "" else text
        out[field] = {**ai, "value": value, "source": source}
    return out


def merge_reextracted(facts_ai, new_case_facts, values, core_fields):
    """Combine facts after node 5 runs again for changed categories.

    Keeps every core fact, keeps a category fact that already has a value in
    the form, takes the new fact otherwise, and drops the rest.
    Returns (facts, fields_replaced); the form resets the replaced fields.
    """
    merged = {f: fact for f, fact in facts_ai.items() if f in core_fields}
    replaced = []
    for field, fact in new_case_facts.items():
        if field in facts_ai and values.get(field, "") != "":
            merged[field] = facts_ai[field]
        else:
            merged[field] = fact
            replaced.append(field)
    return merged, replaced
