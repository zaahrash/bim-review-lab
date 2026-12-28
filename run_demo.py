"""Repeat the original synthetic example from one command."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
def run():
    base = [sys.executable, str(ROOT / "review.py")]
    for rev in ("a", "b"):
        command = base + ["--model", f"data/models/model_{rev}.ifc",
                           "--spec", f"data/requirements/spec_{rev}.json",
                           "--out", f"out/revision-{rev}"]
        if rev == "b":
            command += ["--previous", "out/revision-a/report.json"]
        subprocess.run(command, cwd=ROOT, check=True)

if __name__ == "__main__":
    run()
