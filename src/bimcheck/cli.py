"""Run: python -m bimcheck.cli --model ... --spec ... --grid ... --out ..."""
import argparse
import json
from pathlib import Path
from .engine import validate
from .report import report_html
from .llm import optional_draft


def main():
    parser = argparse.ArgumentParser(description="Original synthetic IFC4 evidence-grounded validation demo.")
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--grid", type=Path, default=Path("data/grid_reference.json"))
    parser.add_argument("--out", type=Path, required=True, help="Output directory")
    parser.add_argument("--previous", type=Path, help="Previous JSON report for evidence comparison")
    parser.add_argument("--reviews", type=Path, help="Manual review records as JSON")
    parser.add_argument("--ollama-model", help="Optional installed local Ollama model (never used for the check itself)")
    args = parser.parse_args()
    result = validate(args.model, args.grid, args.spec, args.previous, args.reviews)
    if args.ollama_model:
        for record in result["results"]:
            record["llm_draft"] = optional_draft(record, args.ollama_model)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.out / "report.html").write_text(report_html(result), encoding="utf-8")
    for record in result["results"]:
        print(f"{record['column']['mark']:4} | {record['status']:7} | {record['revision_change']} | {record['review']}")
    print(f"Reports: {args.out / 'report.html'}, {args.out / 'report.json'}")

if __name__ == "__main__":
    main()
