# Make this demo your own
Allow 30–60 minutes. You need to understand the project, not merely upload it.

## 1. Observe the existing behaviour

Run `python run_demo.py` (using your venv's Python). Open `out/revision-b/report.html` and inspect C05:

- Actual X: 8008 mm. Reference X: 8000 mm.
- Signed difference: +8 mm.
- Active clause ATR-01 rev B: maximum 5 mm.
- So it fails and proposes −8 mm to align exactly. The engineer still has to review the change.

Find `evaluate()` and `retrieve()` in `src/bimcheck/engine.py` and explain where each number came from.

## 2. Modify a fictional requirement yourself

Make a copy of `data/requirements/spec_b.json` called `spec_c.json`. Set the document revision to C. In the clause with ID ATR-01 revision B, mark the existing clause superseded, duplicate it and make the new clause revision C, state active, with tolerance **12 mm**. Update the text consistently.

**Prediction:** C05 now passes even though the geometry is unchanged. C06 remains exactly the same.

Run:

```powershell
.\.venv\Scripts\python.exe review.py --model data/models/model_b.ifc --spec data/requirements/spec_c.json --out out/revision-c --previous out/revision-b/report.json
```

Compare the two reports. Did the C05 evidence fingerprint change? Did C06 stay unchanged? Explain why.

## 3. Add a real test, independently

In `tests/test_validation.py`, inside `TestValidation`, add a method `test_my_revision_c`. Load the new specification and evaluate C05 against it. Your test should assert:

- the status is PASS;
- the deviation remains 8 mm;
- the governing tolerance is 12 mm;
- the evidence fingerprint changes relative to revision B.

Run `python -m unittest discover -s tests -v`. Keep your new test and specification in your own Git commit. Write a short Markdown note describing your prediction, observed result and remaining limitation.

## 4. Explain in an interview (not a script to memorize)

- Why is a deterministic check more reliable than asking an LLM to estimate a dimension?
- Why does C03 abstain, even though its measured geometry is available?
- What should happen to a human-reviewed proposal when only its governing requirement changes?
- What did you personally change, test and learn? Which portions did AI help you write?
- How would you extend this from synthetic placement offsets to real IFC shape checks and competing specification revisions?

This is a small example of retrieval-grounded, reviewable automation. Do not claim real construction model validation, engineering approval or evaluated LLM accuracy.
