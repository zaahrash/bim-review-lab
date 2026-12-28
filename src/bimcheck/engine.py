"""Evaluation core: IFC geometry, retrieval, rule checks, evidence fingerprints."""
import hashlib
import json
import math
from pathlib import Path

import ifcopenshell
from ifcopenshell.util.element import get_psets
from ifcopenshell.util.placement import get_local_placement
from ifcopenshell.util.unit import calculate_unit_scale


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_columns(path: Path) -> list[dict]:
    model = ifcopenshell.open(str(path))
    mm_factor = calculate_unit_scale(model) * 1000
    columns = []
    for element in model.by_type("IfcColumn"):
        pset = get_psets(element).get("Pset_DemoValidation", {})
        placement = element.ObjectPlacement
        # The generated prismatic columns' centreline equals local placement origin.
        # This is deliberately not a generic geometric-centreline inference engine.
        x = float(get_local_placement(placement)[0, 3]) * mm_factor if placement else None
        if x is not None and not math.isfinite(x):
            x = None
        columns.append({
            "guid": element.GlobalId,
            "mark": element.Name or element.GlobalId,
            "ifc_class": element.is_a(),
            "zone": pset.get("Zone"),
            "grid": pset.get("GridRef"),
            "actual_x_mm": round(x, 6) if x is not None else None,
        })
    return sorted(columns, key=lambda x: x["mark"])


def retrieve(spec: dict, column: dict) -> list[dict]:
    """Typed retrieval: exact check, object class, zone; active clauses only."""
    matches = [
        c for c in spec["clauses"]
        if c.get("check") == "grid_alignment"
        and c.get("ifc_class") == column["ifc_class"]
        and c.get("zone") == column["zone"]
        and c.get("state") == "active"
    ]
    return sorted(matches, key=lambda c: (c["id"], c["revision"]))


def valid_number(x):
    return isinstance(x, (float, int)) and not isinstance(x, bool) and math.isfinite(x)


def fingerprint(evidence):
    encoded = json.dumps(evidence, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()[:16]


def evaluate(column: dict, grid: dict, spec: dict, prior: dict | None = None,
             decision: dict | None = None) -> dict:
    clauses = retrieve(spec, column)
    expected = grid["axis_x_mm"].get(column["grid"])
    actual = column["actual_x_mm"]
    delta = round(actual - expected, 6) if valid_number(actual) and valid_number(expected) else None
    status, explanation, proposal = "ABSTAIN", "", None
    tolerance = None
    limits = [c.get("tolerance_mm") for c in clauses]
    if delta is None:
        explanation = "Reference grid or placement missing/invalid; a geometric comparison is not justified."
    elif not clauses:
        explanation = "No active requirement for this column's zone. Ask an engineer which requirement applies."
    elif any(not valid_number(v) or v < 0 for v in limits):
        explanation = "The retrieved requirement has no valid non-negative millimetre tolerance."
    elif len(set(limits)) > 1:
        explanation = "Active requirements specify different tolerances without established precedence. Ask an engineer to resolve the conflict."
    else:
        tolerance = limits[0]
        if abs(delta) <= tolerance:
            status = "PASS"
            explanation = f"Absolute X deviation {abs(delta):g} mm is within {tolerance:g} mm."
        else:
            status = "FAIL"
            explanation = f"Absolute X deviation {abs(delta):g} mm exceeds {tolerance:g} mm."
            proposal = {
                "translation_x_mm": -delta,
                "note": "Geometric alignment proposal only; verify structure, connections, clashes and scope before any model edit.",
            }
    evidence = {"check": "grid_alignment", "column": column, "expected_x_mm": expected, "delta_x_mm": delta, "clauses": clauses}
    stamp = fingerprint(evidence)
    delta_note = "NEW" if prior is None else ("UNCHANGED" if prior.get("fingerprint") == stamp else "CHANGED — recheck")
    if decision and decision.get("fingerprint") != stamp:
        review = "STALE DECISION — re-review"
    elif decision and decision.get("decision") in {"reviewed", "rejected", "needs_clarification"}:
        review = f"Human record: {decision['decision']}"
    elif status != "PASS":
        review = "HUMAN REVIEW REQUIRED"
    else:
        review = "No issue in this check (not structural approval)"
    return {**evidence, "status": status, "tolerance_mm": tolerance,
            "explanation": explanation, "proposal": proposal, "fingerprint": stamp,
            "revision_change": delta_note, "review": review}


def validate(model_path: Path, grid_path: Path, spec_path: Path,
             prior_path: Path | None = None, review_path: Path | None = None) -> dict:
    grid, spec = load_json(grid_path), load_json(spec_path)
    prior = {r["column"]["guid"]: r for r in load_json(prior_path)["results"]} if prior_path else {}
    records = load_json(review_path)["decisions"] if review_path else {}
    results = [evaluate(c, grid, spec, prior.get(c["guid"]), records.get(c["guid"])) for c in read_columns(model_path)]
    return {"model": model_path.name, "spec_document": spec["document"], "spec_revision": spec["revision"], "results": results}
