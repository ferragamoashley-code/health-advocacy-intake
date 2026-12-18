"""Run the whole intake workflow with one command, without the app.

    python run_workflow.py --stub     fixed replies, no API key
    python run_workflow.py            real Claude, needs ANTHROPIC_API_KEY

The volunteer's choices come from a saved synthetic session
(tests/data/test_session.json). Add --audio FILE to start from a recording
instead of the saved transcript (needs ASSEMBLYAI_API_KEY).
Synthetic test data only.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from intake import extract
from intake.config import ROOT, load_schema, load_settings
from intake.draft_note import draft_note
from intake.frame import build_record
from intake.save_case import save_case
from intake.transcribe import TranscriptionError, transcribe
from intake.validate import validate_case
from intake.volunteer_review import (apply_review, is_category_change_pending,
                                     merge_reextracted)

TRANSCRIPT = ROOT / "tests/presidio/fixtures/intake_en_identifiers_transcript.json"
SESSION = ROOT / "tests/data/test_session.json"


def validate(call_date, categories, facts, schema):
    result = validate_case(build_record(call_date, categories, facts, schema), schema)
    return result or {"missing": [], "invalid": [], "urgent": []}


def run(text, session, schema, settings):
    """Nodes 3 to 9 for one transcript. Returns the output folder."""
    call_date = session["call_date"]

    print("Nodes 3-5: extracting facts and categorizing")
    core, narrative_ai = extract.extract_core_facts(text, call_date, schema, settings)
    suggested = extract.categorize(text, core, schema, settings)["categories"]
    case = extract.extract_category_facts(text, call_date, suggested, schema, settings)
    facts_ai = {**core, **case}

    categories, reextractions = suggested, []
    chosen = sorted(session.get("categories") or suggested)
    if is_category_change_pending(chosen, categories):
        print(f"Node 7: volunteer changes categories to {', '.join(chosen)}; "
              "re-running node 5")
        case = extract.extract_category_facts(text, call_date, chosen, schema, settings)
        values = {f: "" if v["value"] is None else str(v["value"])
                  for f, v in facts_ai.items()}
        facts_ai, _ = merge_reextracted(facts_ai, case, values, schema["core"])
        reextractions.append({"from": categories, "to": chosen})
        categories = chosen

    print("Nodes 6-7: validating and applying the volunteer's edits")
    values = {f: "" if v["value"] is None else str(v["value"])
              for f, v in facts_ai.items()}
    values.update(session.get("edits", {}))
    facts = apply_review(facts_ai, values, session.get("reject", []))
    narrative = session.get("narrative") or narrative_ai
    result = validate(call_date, categories, facts, schema)
    denied = [u for u in result["urgent"] if u in session.get("deny_urgency", [])]
    approved = [u for u in result["urgent"] if u not in denied]
    print(f"  missing: {', '.join(result['missing']) or 'none'}")
    print(f"  invalid: {', '.join(result['invalid']) or 'none'}")
    print(f"  urgent:  {', '.join(result['urgent']) or 'none'}")

    print("Node 8: drafting the case note")
    note = draft_note(facts, narrative, categories, result["missing"], approved, settings)

    print("Node 9: de-identifying the audit log and saving")
    return save_case({
        "call_date": call_date, "model": extract.model_name(settings),
        "transcript": text,
        "categories_ai": suggested, "categories_final": categories,
        "category_reextractions": reextractions,
        "facts_ai": facts_ai, "facts_final": facts,
        "narrative_ai": narrative_ai, "narrative_final": narrative,
        "validation": {k: result[k] for k in ("missing", "invalid", "urgent")},
        "urgent_approved": approved, "urgent_denied": denied,
    }, note, settings)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the intake workflow end to end.")
    parser.add_argument("--stub", action="store_true",
                        help="use fixed replies instead of Claude")
    parser.add_argument("--audio", type=Path, help="recording to transcribe")
    parser.add_argument("--transcript", type=Path, default=TRANSCRIPT)
    parser.add_argument("--session", type=Path, default=SESSION)
    args = parser.parse_args(argv)
    if args.stub:
        os.environ["INTAKE_LLM"] = "stub"

    schema, settings = load_schema(), load_settings()
    if args.audio:
        print("Node 2: transcribing")
        try:
            transcript = transcribe(args.audio.read_bytes(), settings)
        except TranscriptionError as err:
            sys.exit(f"Transcription failed: {err}")
        if not transcript["is_english"]:
            sys.exit("Not detected as English: handle this intake manually.")
    else:
        transcript = json.loads(args.transcript.read_text(encoding="utf-8"))
    session = json.loads(args.session.read_text(encoding="utf-8"))
    folder = run(transcript["text"], session, schema, settings)
    print(f"Saved case_note.md and audit_log.json to {folder}")
    return folder


if __name__ == "__main__":
    main()
