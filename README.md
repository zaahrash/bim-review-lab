# BIM Review Lab
**Evidence-grounded IFC validation, requirement retrieval, and human review**

An original educational research prototype. It answers a narrow, reproducible question: when a structural column is offset from its coordination grid, can software locate the relevant project requirement, quantify the discrepancy and propose a correction, while refusing to guess when documents conflict?

Every model, grid schedule and requirement in this repository is fictional and made for this demo. No client, employer, hiring-challenge, or real building data is included. This is a starting point for an AI-assisted learning project, not a finished production product or an engineering approval system.

## Visual example

![Synthetic IFC4 model, revisions A and B](docs/model-overview.svg)

![C05: changed governing tolerance, unchanged column geometry](docs/column-detail.svg)

## Quick start (Windows / PowerShell)

1. Download and unzip the project. Open its folder in VS Code, then **Terminal → New Terminal**.
2. Install Python 3.12 if needed. Run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_demo.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

3. Open `out/revision-b/report.html` in your browser. The report is self-contained and does not send anything over the Internet. Precomputed reports are already in `sample-output/`, so you can also inspect them without installing Python.

On macOS/Linux use `python3 -m venv .venv` and `.venv/bin/python` in place of the Windows commands.

The bundled IFC files are **real IFC4 files** generated using IfcOpenShell. They have six centred rectangular extruded columns, stable IFC GlobalIds, a spatial structure and custom grid/zone properties. They can be inspected with an IFC viewer. To regenerate them:

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m bimcheck.generate
```

## How it works

```text
IFC4 model -> read column GlobalId, world X placement, GridRef, Zone
                                       |
Reference grid schedule -> expected X  |  fictional requirements
                                       +--> retrieve active clauses by class + zone + check
                                       |
                        deterministic signed tolerance check
                                       |
                     PASS | FAIL + proposed X shift | ABSTAIN
                                       |
                     evidence fingerprint + revision comparison
                                       |
                       JSON evidence + HTML review report
```

- **Measure:** IfcOpenShell reads the nested local placements and converts coordinates to millimetres. In these synthetic centred prismatic columns, the placement origin is the centreline; this is *not* a general geometric-centreline inference engine.
- **Retrieve:** a typed rule search selects active clauses matching the check, IFC class and zone. It is intentionally transparent; it is not vector RAG or semantic search. A superseded clause is excluded.
- **Check:** for a known expected X, signed discrepancy = actual X − expected X. Exactly on the tolerance boundary passes. A failing check suggests the opposite X shift but never edits the IFC file.
- **Abstain:** if information is missing, invalid, or the active tolerances conflict, no correction is proposed. An engineer needs to resolve the evidence.
- **Revalidate:** the evidence fingerprint covers the stable object ID, geometry, target, and applicable clause contents/versions, not the whole document revision number. A change to another object or irrelevant rule needlessly should not invalidate the current check.
- **Human review:** optional manual decisions are attached to a fingerprint. A stale fingerprint is flagged for re-review. A review record never overrides the deterministic status, approves engineering design or authorizes edits.

## Demonstration results

Revision A: two passes, two failures and two abstentions. In revision B C02 moves from 18 mm to 4 mm offset; C05 keeps its 8 mm offset but its requirement changes from 10 mm to 5 mm. C06 is an unchanged failure. This distinguishes geometry changes, requirement changes, and unchanged evidence.

| Column | Revision A | Revision B | What changed? |
| --- | --- | --- | --- |
| C01 | PASS (3 mm ≤ 10 mm) | PASS | None |
| C02 | FAIL (18 mm > 10 mm) | PASS (4 mm ≤ 10 mm) | Model placement |
| C03 | ABSTAIN | ABSTAIN | 10 mm vs 20 mm conflict remains |
| C04 | ABSTAIN | ABSTAIN | No active requirement |
| C05 | PASS (8 mm ≤ 10 mm) | FAIL (8 mm > 5 mm) | Governing requirement only |
| C06 | FAIL (22 mm > 10 mm) | FAIL | None |

For a custom run:

```powershell
.\.venv\Scripts\python.exe review.py --model data/models/model_b.ifc --spec data/requirements/spec_b.json --out out/custom --previous out/revision-a/report.json
```

Optional `--reviews review-records.json`: use the exact column `guid` and `fingerprint` from the JSON report and record your own review. For example (replace both placeholders with actual values):

```json
{"decisions":{"<column-guid>":{"fingerprint":"<evidence-id>","decision":"needs_clarification"}}}
```

Supported decisions: `reviewed`, `rejected`, `needs_clarification`. This is just an educational review log, not authenticated user identity or approval.

### Optional local LLM text drafting

The core requires no model, API key, account or external service. If you have **already installed** Ollama and a local model, pass `--ollama-model <installed-model-name>` to `review.py`. The adapter uses only the local Ollama endpoint at 127.0.0.1 and supplies the selected evidence as JSON. It skips LLM calls entirely when the evaluation abstains. Draft wording is labelled unverified and is never used to change results. The interface was tested with a mocked HTTP response; a live LLM was not tested. Do not present this as evaluated generative AI.

## Structure

- `data/models/`: the two synthetic IFC4 files.
- `data/grid_reference.json`: independent fictional reference axes.
- `data/requirements/`: fictional requirements, active and superseded.
- `src/bimcheck/generate.py`: reproducible synthetic model generator.
- `src/bimcheck/engine.py`: retrieval, measurement, rules and evidence IDs.
- `src/bimcheck/report.py`: HTML review display.
- `src/bimcheck/llm.py`: optional local wording interface.
- `tests/test_validation.py`: automated checks and edge cases.
- `LEARN.md`: short learning exercise to make a genuine new contribution.

## Scope and limitations

Only the X-axis position of purpose-built IFC columns is checked, against an independent fictional grid schedule. No arbitrary IFC object centreline extraction, IFC clash detection, structure-specific tolerances, engineering safety checks, model mutation, approval automation, graph databases, or production-quality AI evaluation are claimed. Geometry proposals must be reviewed by a qualified engineer for other dependencies. A practical research extension is to test full IFC geometry and document retrieval separately against a larger, independently annotated benchmark.

**Portfolio note:** this repository begins as an AI-assisted learning scaffold. Run the tests, implement the exercise and record your own changes before presenting it; be explicit about AI assistance and what you personally implemented. Do not imply that the project was already completed before this exercise.
