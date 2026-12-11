# Health Advocacy Intake

[![Protocol unit tests](https://github.com/ferragamoashley-code/health-advocacy-intake/actions/workflows/tests.yml/badge.svg)](https://github.com/ferragamoashley-code/health-advocacy-intake/actions/workflows/tests.yml)

Black-box unit tests for the atomic protocols in an AI-assisted intake workflow for health advocacy nonprofits.

See [How it works](#how-it-works) for the prototype workflow.

## How it works

The synthetic prototype accepts an uploaded recording or a saved transcript. Recording calls through Vonage and a consent checkbox are planned. Validation shows missing or invalid fields during volunteer review. A pending category change blocks drafting until the volunteer re-extracts the category facts. When the volunteer saves, the app writes the edited case note and redacts the audit log before writing that log.

```mermaid
flowchart TB
    volunteer_in(["Intake volunteer"]):::person
    source_choice{"Volunteer chooses<br/>upload a recording or use a saved transcript"}:::decision
    uploaded_recording[("Uploaded recording<br/>WAV, MP3 or M4A")]:::data
    intake_en_identifiers_transcript[("intake_en_identifiers_transcript.json")]:::data
    settings[("settings.yaml")]:::data
    case_schema[("case_schema.yaml")]:::data
    note_template[("note_template.md")]:::data
    transcribe["<i>Atomic protocol</i><br/><b>Transcribe</b><br/>Uses AssemblyAI to transcribe the call with speaker labels and language detection."]:::atomic
    language_check{"Glue rule<br/>English check passes, or not"}:::decision
    run_stops{{"Run stops"}}:::stop
    extract_core_facts["<b>Extract core facts</b><br/>Uses Claude to extract core facts, source quotes and a narrative."]:::untyped
    categorize["<b>Categorize</b><br/>Uses Claude to suggest case categories with a reason and source quote."]:::untyped
    extract_category_facts["<b>Extract category facts</b><br/>Uses Claude to extract facts and quotes for the assigned categories."]:::untyped
    validate_case["<i>Atomic protocol</i><br/><b>Validate case</b><br/>Uses Pandera to report missing fields, invalid values and urgency flags."]:::atomic
    app["<b>App</b><br/>Streamlit lets the volunteer check the transcript, revise facts and decide which urgency flags to keep."]:::untyped
    category_check{"Glue rule<br/>category change is pending, or not"}:::decision
    category_choice{"Volunteer chooses<br/>re-extract or continue reviewing"}:::decision
    review_choice{"Volunteer chooses<br/>revise the record or draft the note"}:::decision
    draft_note["<b>Draft note</b><br/>Fills the note template and uses Claude for the issue summary and next steps."]:::untyped
    save_choice{"Volunteer chooses<br/>edit the draft or save it"}:::decision
    audit_record[/"Review record collected during intake"/]:::data
    deidentify_log["<i>Atomic protocol</i><br/><b>Deidentify log</b><br/>Uses Presidio to redact the audit log for evaluation."]:::atomic
    output_files[/"Output files: case_note.md, audit_log.json"/]:::data
    volunteer_out(["Intake volunteer"]):::person

    volunteer_in -- "input mode and call date (str, date)" --> source_choice
    source_choice -- "upload · selected recording (audio file)" --> uploaded_recording
    source_choice -- "saved · selected transcript (JSON file)" --> intake_en_identifiers_transcript
    uploaded_recording -- "recording (bytes)" --> transcribe
    settings -- "transcription settings (dict)" --> transcribe
    transcribe -- "transcript and language result (dict)" --> language_check
    language_check -- "fails · manual-intake notice (str)" --> run_stops
    language_check -- "passes · transcript (dict)" --> extract_core_facts
    intake_en_identifiers_transcript -- "saved transcript (dict)" --> extract_core_facts
    case_schema -- "case field definitions (dict)" --> extract_core_facts
    extract_core_facts -- "core facts and narrative (dict, str)" --> categorize
    categorize -- "assigned categories (list[str])" --> extract_category_facts
    extract_category_facts -- "assembled case record (DataFrame)" --> validate_case
    validate_case -- "missing, invalid and urgent flags (dict)" --> app
    app -- "reviewed record and category selection (dict)" --> category_check
    category_check -- "pending · approval unavailable (str)" --> category_choice
    category_choice -- "re-extract · updated categories (list[str])" --> extract_category_facts
    category_choice -- "continue reviewing · edited case record (DataFrame)" --> validate_case
    category_check -- "clear · reviewed case record (dict)" --> review_choice
    review_choice -- "revise · edited case record (DataFrame)" --> validate_case
    review_choice -- "draft · reviewed facts and approved flags (dict)" --> draft_note
    note_template -- "case note template (str)" --> draft_note
    draft_note -- "editable draft note (str)" --> save_choice
    save_choice -- "edit · revised note (str)" --> save_choice
    save_choice -. "save · collect the review log" .-> audit_record
    audit_record -- "audit log (dict)" --> deidentify_log
    deidentify_log -. "then, complete the save" .-> output_files
    output_files -- "saved path and redacted log (str, dict)" --> volunteer_out

    classDef atomic fill:#1F3A5F,stroke:#1F3A5F,color:#FFFFFF
    classDef disposable fill:#DCE9F5,stroke:#5B9BD5,color:#1F3A5F
    classDef untyped fill:#FFFFFF,stroke:#6B7280,color:#1F2937
    classDef data fill:#F3F4F6,stroke:#6B7280,color:#1F2937
    classDef person fill:#FFFFFF,stroke:#1F3A5F,color:#1F3A5F
    classDef decision fill:#FFFFFF,stroke:#1F3A5F,color:#1F3A5F
    classDef stop fill:#FDECEC,stroke:#B42318,color:#7A271A
```

## Protocols

| Protocol | Status | Details |
|---|---|---|
| AssemblyAI (transcription) | Complete (46 passed, 5 skipped) | [tests/assemblyai](tests/assemblyai/README.md) |
| Pandera (schema validation) | Complete (26 passed) | [tests/pandera](tests/pandera/README.md) |
   | Presidio (de-identification) | Complete (32 passed) | [tests/presidio](tests/presidio/README.md) |
| Vonage (call recording) | Not tested (no license) | [tests/vonage](tests/vonage/README.md) |

## Prototype

`app.py` is a working Streamlit prototype of the full intake workflow. An uploaded recording or saved transcript goes in; a reviewed case note and a de-identified audit log come out.

| Node | Step | File |
|---|---|---|
| 1 | Record call (Vonage) | not included, no license; upload a recording instead |
| 2 | Transcribe (AssemblyAI) | `intake/transcribe.py` |
| 3 | Extract core facts and narrative (Claude) | `intake/extract.py` |
| 4 | Categorize case (Claude) | `intake/extract.py` |
| 5 | Extract category-specific facts (Claude) | `intake/extract.py` |
| — | Build case data frame | `intake/frame.py` |
| 6 | Validate against case schema (Pandera) | `intake/validate.py` |
| 7 | Volunteer review | `app.py` |
| 8 | Draft case note (Claude + template) | `intake/draft_note.py` |
| 9 | De-identify audit log (Presidio) | `intake/deidentify.py` |

Claude extracts every fact with the quote it came from, and the volunteer reviews everything before use: they can edit, fill in or reject facts, change the case category (which re-runs node 5), and approve or deny urgency flags. Nodes 6 and 9 use the same configuration as the tested protocols in `tests/`. The prototype uses Claude Sonnet 5.5 (`config/settings.yaml`) and is for synthetic test calls only.

## Setup

### Requirements

- Python 3.12
- An [AssemblyAI](https://www.assemblyai.com/) API key (transcription tests and new recordings)
- An [Anthropic](https://console.anthropic.com/) API key (the prototype app)
- Pandera and Presidio tests need no keys and run offline once installed

### Install

```
git clone https://github.com/ferragamoashley-code/health-advocacy-intake-repo.git
cd health-advocacy-intake-repo
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` includes the spaCy `en_core_web_lg` model (about 400 MB) that Presidio uses.

### API keys

Add both keys to your shell profile (`~/.zshrc` on a Mac), then run `source ~/.zshrc`:

```
export ASSEMBLYAI_API_KEY="your-key"
export ANTHROPIC_API_KEY="your-key"
```

### Run the tests

```
python -m pytest tests/pandera -v
python -m pytest tests/presidio -v
python -m pytest tests/assemblyai -v --timeout=720
```

The 60-minute AssemblyAI test runs only on request:

```
RUN_MANUAL=1 python -m pytest tests/assemblyai -k long_call_60min --timeout=2400
```

On GitHub, `.github/workflows/tests.yml` runs the Pandera and Presidio tests on every push, and the AssemblyAI tests every Monday or by hand from the Actions tab. The AssemblyAI job needs a repository secret named `ASSEMBLYAI_API_KEY` (Settings → Secrets and variables → Actions).

### Run the prototype

```
streamlit run app.py
```

The app opens in your browser. Upload a recording, or choose **Use a saved transcript** to skip transcription. Saved cases go to `outputs/`, which is git-ignored, because case notes contain client details. **Use synthetic test calls only.**

Settings, the case schema and the case note template are in `config/`.