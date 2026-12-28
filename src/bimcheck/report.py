"""Self-contained HTML evidence report (no JavaScript or Internet required)."""
from html import escape
from collections import Counter


def e(value):
    return escape(str(value))


def report_html(report: dict) -> str:
    rows = report["results"]
    counts = Counter(r["status"] for r in rows)
    cards = []
    for r in rows:
        c = r["column"]
        clauses = "".join(f"<li><b>{e(q['id'])} · rev {e(q['revision'])}</b> {e(q['text'])}</li>" for q in r["clauses"]) or "<li>No matching active clause.</li>"
        proposal = f"<p class='proposal'>Proposed X shift: <b>{e(r['proposal']['translation_x_mm'])} mm</b>. {e(r['proposal']['note'])}</p>" if r["proposal"] else ""
        local_draft = f"<details><summary>Optional local LLM wording draft (unverified)</summary><p>{e(r['llm_draft'])}</p></details>" if "llm_draft" in r else ""
        actual, expected = c["actual_x_mm"], r["expected_x_mm"]
        delta = r["delta_x_mm"]
        # Exaggerated local deviation diagram, not a scaled construction drawing.
        pos = max(40, min(280, 160 + float(delta or 0) * 4))
        svg = f"""<svg viewBox="0 0 320 65" role="img" aria-label="Schematic offset diagram, deviation exaggerated">
<line x1="20" x2="300" y1="34" y2="34" stroke="#94a3b8"/><line x1="160" x2="160" y1="5" y2="57" stroke="#0f766e" stroke-dasharray="4 4"/>
<rect x="{pos-7}" y="25" width="14" height="18" rx="2" fill="#334155"/><text x="160" y="12" font-size="9" text-anchor="middle" fill="#115e59">reference grid</text>
<text x="{pos}" y="57" font-size="9" text-anchor="middle" fill="#334155">model</text></svg>""" if delta is not None else ""
        cards.append(f"""<article class="{e(r['status'].lower())}">
<div class="top"><div><h2>{e(c['mark'])} · grid {e(c['grid'])}</h2><span class="muted">{e(c['ifc_class'])} / {e(c['zone'])} · GUID {e(c['guid'])}</span></div><b class="badge">{e(r['status'])}</b></div>
<div class="numbers"><div><small>Model X</small><strong>{e(actual)} mm</strong></div><div><small>Reference X</small><strong>{e(expected)} mm</strong></div><div><small>Signed deviation</small><strong>{e(delta)} mm</strong></div></div>
{svg}<p><b>{e(r['explanation'])}</b></p><h3>Retrieved requirement evidence</h3><ul>{clauses}</ul>{proposal}
<footer><b>{e(r['review'])}</b><br><span class="muted">Revision: {e(r['revision_change'])} · evidence ID {e(r['fingerprint'])}</span></footer>{local_draft}</article>""")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BIM Review Lab</title>
<style>
*{{box-sizing:border-box}} body{{margin:0;background:#f3f6f7;font:15px/1.5 system-ui,sans-serif;color:#142c39}} header{{background:#163b49;color:white;padding:34px max(24px,calc((100vw - 1200px)/2));border-bottom:5px solid #2dd4bf}} header h1{{font-size:clamp(28px,4vw,42px);margin:0}} header p{{color:#cfdee3;max-width:760px;margin:9px 0 0}} main{{max-width:1200px;margin:auto;padding:24px}} .stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:20px}} .stats div{{background:white;border:1px solid #d5e0e4;border-radius:10px;padding:13px}} .stats strong{{font-size:26px;display:block}} .good{{color:#166534}} .bad{{color:#991b1b}} .hold{{color:#92400e}} .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,470px),1fr));gap:16px}} article{{background:white;border:1px solid #d6e0e4;border-left:5px solid;border-radius:10px;padding:21px}} article.pass{{border-left-color:#16a34a}} article.fail{{border-left-color:#dc2626}} article.abstain{{border-left-color:#d97706}} .top{{display:flex;justify-content:space-between;align-items:start;gap:12px}} h2{{margin:0;font-size:21px}} h3{{font-size:13px;text-transform:uppercase;letter-spacing:.03em;margin:16px 0 4px}} .muted,small{{color:#546c77;font-size:12px;overflow-wrap:anywhere}} .badge{{font-size:12px;padding:5px 9px;border-radius:99px;background:#eef2f5}} .pass .badge{{background:#dcfce7;color:#166534}} .fail .badge{{background:#fee2e2;color:#991b1b}} .abstain .badge{{background:#fef3c7;color:#92400e}} .numbers{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:17px 0 2px;background:#f5f8f8;padding:12px;border-radius:7px}} .numbers strong{{display:block;font:600 16px system-ui}} svg{{width:100%;height:auto;max-height:90px}} ul{{padding-left:19px;margin-top:5px}} li{{padding:3px 0;font-size:14px}} .proposal{{background:#f0fdfa;border:1px solid #99f6e4;padding:10px;border-radius:7px}} footer{{padding-top:12px;margin-top:14px;border-top:1px solid #d6e0e4;font-size:13px}} .caution{{padding:16px;background:#fff7ed;border:1px solid #fed7aa;border-radius:8px;margin:20px 0;font-size:13px}} details{{margin-top:12px}}
</style></head><body><header><span>ORIGINAL SYNTHETIC IFC4 · EDUCATIONAL PROTOTYPE</span><h1>BIM Review Lab</h1><p>Evidence-grounded grid alignment assessment · requirement retrieval · explainable human review.</p><p>Model: {e(report['model'])} · Fictional specification revision {e(report['spec_revision'])}</p></header>
<main><div class="stats"><div><span>PASS</span><strong class="good">{counts['PASS']}</strong>Within this check</div><div><span>FAIL</span><strong class="bad">{counts['FAIL']}</strong>Proposal needs review</div><div><span>ABSTAIN</span><strong class="hold">{counts['ABSTAIN']}</strong>Clarification needed</div></div>
<div class="caution"><b>Not engineering approval.</b> Only X-coordinate alignment of the synthetic centred columns is checked. The sketches exaggerate offsets. No structural, clash, or safety decision is made and no IFC object is edited.</div><div class="grid">{''.join(cards)}</div></main></body></html>"""
