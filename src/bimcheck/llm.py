"""Optional LOCAL Ollama wording draft. It cannot change a validation decision."""
import json
from urllib.request import Request, urlopen

def draft_prompt(result):
    evidence = {k: result[k] for k in ("column", "status", "expected_x_mm", "delta_x_mm", "tolerance_mm", "clauses", "proposal")}
    return (
        "You are writing a short review note for an engineer. Use only the following JSON evidence. "
        "Do not invent a clause, dimension, safety claim or approval. No model changes are authorized. "
        "Return plain text, at most three sentences, citing the clause ID/revision.\n"
        + json.dumps(evidence, ensure_ascii=False)
    )


def optional_draft(result, model):
    if result["status"] == "ABSTAIN":
        return "Not requested: unresolved evidence needs human clarification."
    request = Request("http://127.0.0.1:11434/api/generate",
                      data=json.dumps({"model": model, "prompt": draft_prompt(result), "stream": False}).encode(),
                      headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=30) as response:
            payload = json.load(response)
        return str(payload["response"])[:2000]
    except (OSError, ValueError, KeyError) as exc:
        return f"Local wording model unavailable ({type(exc).__name__}); deterministic evidence remains authoritative."
