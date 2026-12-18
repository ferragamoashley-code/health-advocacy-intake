"""Glue (8 -> 9): write the case note and the de-identified audit log."""

import datetime as dt
import json

from .config import outputs_dir
from .deidentify import deidentify_log


def save_case(log, note, settings):
    """log: the review log without case_id and case_note. Returns the folder."""
    case_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    folder = outputs_dir(settings) / case_id
    folder.mkdir()
    (folder / "case_note.md").write_text(note, encoding="utf-8")
    clean = deidentify_log({"case_id": case_id, **log, "case_note": note})
    (folder / "audit_log.json").write_text(
        json.dumps(clean, indent=2, default=str), encoding="utf-8")
    return folder
