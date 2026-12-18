"""The whole workflow, from transcript to saved files, with fixed replies."""

import json

import pytest

import run_workflow


@pytest.fixture
def outputs(monkeypatch, tmp_path):
    monkeypatch.setenv("INTAKE_LLM", "stub")
    monkeypatch.setattr("intake.save_case.outputs_dir", lambda settings: tmp_path)
    return tmp_path


def test_saves_note_and_deidentified_log(outputs):
    folder = run_workflow.main(["--stub"])
    assert "Dana Whitlock" in (folder / "case_note.md").read_text(encoding="utf-8")
    raw = (folder / "audit_log.json").read_text(encoding="utf-8")
    for identifier in ("Whitlock", "5555550142", "555-0142", "AB12345C", "11201"):
        assert identifier not in raw
    log = json.loads(raw)
    assert log["categories_final"] == ["appeal", "eligibility"]
    assert log["category_reextractions"] == [
        {"from": ["appeal"], "to": ["appeal", "eligibility"]}]
    assert log["validation"]["urgent"] == ["appeal_deadline_within_14_days"]


def test_not_english_stops_before_claude(outputs, monkeypatch, tmp_path):
    monkeypatch.setattr(run_workflow, "transcribe",
                        lambda audio, settings: {"text": "…", "is_english": False})
    audio = tmp_path / "call.wav"
    audio.write_bytes(b"audio")
    with pytest.raises(SystemExit, match="Not detected as English"):
        run_workflow.main(["--stub", "--audio", str(audio)])
    assert not list(tmp_path.glob("*/case_note.md"))
