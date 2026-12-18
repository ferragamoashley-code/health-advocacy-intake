"""Fixed replies in place of Claude, for tests and keyless runs.

Used when the environment variable INTAKE_LLM is "stub". The replies match the
bundled synthetic transcript, whatever transcript is sent.
"""

from types import SimpleNamespace


def _stated(value, quote):
    return {"value": value, "quote": quote, "status": "stated"}


REPLIES = {
    "record_core_facts": {
        "client_name": _stated("Dana Whitlock", "Dana Whitlock."),
        "contact_number": _stated("5555550142", "555-555-0142."),
        "zip_code": _stated("11201", "11201."),
        "care_gap": _stated("no", "They denied my power wheelchair."),
        "narrative": "The client's plan denied a power wheelchair. The client "
                     "wants to appeal and has a deadline of November 16.",
    },
    "record_categories": {
        "categories": ["appeal"],
        "rationale": "The client wants to challenge a denial.",
        "quote": "They denied my power wheelchair.",
    },
    "record_case_facts": {
        "service_or_medication": _stated("power wheelchair",
                                         "They denied my power wheelchair."),
        "appeal_due_date": _stated("2026-11-16",
                                   "I have to appeal by November 16th."),
        "household_income": _stated(54000, "About $54,000 a year."),
    },
    "write_note_sections": {
        "issue_summary": "The plan denied a power wheelchair and the client "
                         "wants to appeal.",
        "next_steps": ["Request a copy of the denial letter.",
                       "File the appeal before the deadline."],
    },
}


class StubClient:
    """Answers messages.create with the fixed reply for the tool it is given."""

    def __init__(self):
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, *, tools, **_):
        name = tools[0]["name"]
        block = SimpleNamespace(type="tool_use", name=name, input=REPLIES[name])
        return SimpleNamespace(content=[block])
