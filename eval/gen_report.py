"""Phase 3/4 generation tables with CIs and paired McNemar tests.

    python -m eval.gen_report --ref NAME NAME [NAME...] --out reports/x.md
"""
from __future__ import annotations

import argparse
import json
import os
from collections import Counter

from eval.generation import score, summarize
from eval.sample import stratified
from rag import answers, stats


def majority_baseline() -> list[dict]:
    """Always 'Yes' on yes/no questions, the most common answer otherwise,
    abstain never. Scored like a run."""
    qs = stratified()
    ent = Counter(answers.normalize(q.answer) for q in qs
                  if q.qtype != "null_query" and not answers.is_yes_no(q.answer))
    top = ent.most_common(1)[0][0]
    rows = []
    for q in qs:
        null = q.qtype == "null_query"
        pred = "Yes" if (q.answer and answers.is_yes_no(q.answer)) else top
        rows.append({"qid": q.qid, "qtype": q.qtype, "null": null,
                     "abstained": False,
                     "correct": 0.0 if null else
                     float(answers.correct(pred, q.answer)),
                     "seconds": 0.0, "prompt_tokens": 0,
                     "output_tokens": 0})
    return rows


def _fmt(c):
    if c is None:
        return "—"
    return f"{100 * c['mean']:.1f} [{100 * c['lo']:.1f}, {100 * c['hi']:.1f}]"


def _p(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def table(names: list[str], ref: str, out: str | None = None) -> str:
    runs = {"majority": majority_baseline()}
    for n in names:
        runs[n] = score(n)
    order = ["majority"] + names
    note = ("Sample: 301 answerable + 100 null MultiHop-RAG queries "
            "(seeded, stratified by type). % with 95% bootstrap CI. "
            f"Δ = paired difference in answerable correctness vs `{ref}`, "
            "exact McNemar.")
    head = ("| config | correct (answerable) | abstain on null | "
            "false abstain | cited passage has evidence | evidence facts "
            "cited | evidence facts in context | p50 s | p95 s | "
            "prompt tok | Δ correct |")
    lines = [note, "", head, "|" + "---|" * 11]
    ref_rows = {r["qid"]: r for r in runs[ref] if not r["null"]}
    summary = {}
    for n in order:
        s = summarize(runs[n]) if n != "majority" else {
            "correct_answerable": stats_ci([r["correct"] for r in runs[n]
                                            if not r["null"]]),
            "abstain_on_null": None, "false_abstain": None,
            "p50_s": 0, "p95_s": 0, "prompt_tokens_mean": 0}
        summary[n] = s
        delta = "—"
        if n != ref:
            mine = {r["qid"]: r for r in runs[n] if not r["null"]}
            q = sorted(ref_rows)
            mc = stats.mcnemar([ref_rows[i]["correct"] for i in q],
                               [mine[i]["correct"] for i in q])
            d = (sum(mine[i]["correct"] for i in q)
                 - sum(ref_rows[i]["correct"] for i in q)) / len(q)
            delta = (f"{100 * d:+.1f} ({mc['only_a']}↔{mc['only_b']}, "
                     f"p={_p(mc['p'])})")
            s["delta"] = {"diff": d, **mc}
        lines.append(
            f"| `{n}` | {_fmt(s['correct_answerable'])} | "
            f"{_fmt(s.get('abstain_on_null'))} | "
            f"{_fmt(s.get('false_abstain'))} | "
            f"{_fmt(s.get('cite_evidence_precision'))} | "
            f"{_fmt(s.get('cite_fact_recall'))} | "
            f"{_fmt(s.get('ctx_fact_recall'))} | {s['p50_s']:.1f} | "
            f"{s['p95_s']:.1f} | {s['prompt_tokens_mean']:.0f} | {delta} |")
    types = ["comparison_query", "inference_query", "temporal_query",
             "null_query"]
    lines += ["", "Correct by query type (null = abstained):", "",
              "| config | " + " | ".join(types) + " |",
              "|" + "---|" * (len(types) + 1)]
    for n in order:
        bt = summary[n].get("by_type") or _by_type(runs[n])
        lines.append(f"| `{n}` | " + " | ".join(
            f"{100 * bt.get(t, 0):.1f}" for t in types) + " |")
    text = "\n".join(lines) + "\n"
    if out:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w") as f:
            f.write(text)
        with open(out.replace(".md", ".json"), "w") as f:
            json.dump(summary, f, indent=1, default=float)
    return text


def stats_ci(v):
    m, lo, hi = stats.bootstrap_ci(v)
    return {"mean": m, "lo": lo, "hi": hi, "n": len(v)}


def _by_type(rows):
    out = {}
    for t in {r["qtype"] for r in rows}:
        v = [r["correct"] for r in rows if r["qtype"] == t]
        out[t] = sum(v) / len(v)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    print(table(a.names, a.ref, a.out))


if __name__ == "__main__":
    main()
