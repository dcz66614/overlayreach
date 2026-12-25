#!/usr/bin/env python3
"""Fail-closed verification: census recompute, composition closure,
gate, controls, audit, text numbers vs summary.json, tests."""
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
fails = []


def check(name, ok, extra=""):
    print(("PASS" if ok else "FAIL"), name, extra)
    if not ok:
        fails.append(name)


S = json.loads((ROOT / "results/summary.json").read_text())
census = [json.loads(l) for l in
          (ROOT / "data/census.jsonl").read_text().splitlines() if l.strip()]
frame = json.loads((ROOT / "data/frame.json").read_text())
check("census_n_2000", len(census) == 2000, str(len(census)))
check("census_matches_frame",
      sorted(r["name"] for r in census) == sorted(r["name"] for r in frame))
check("frame_sha256", hashlib.sha256(
    (ROOT / "data/frame.json").read_bytes()).hexdigest() == S["frame"]["sha256"])
counts = Counter(r["class"] for r in census)
check("counts_recompute", dict(counts) == S["counts"], str(counts))
hl = S["headline"]
check("headline_recompute",
      hl["truly"] == counts["truly_unresolved"] and
      hl["resolved"] == counts["resolved"] and
      hl["pct"] == round(100 * hl["truly"] / hl["denominator"], 2))
check("composition_closure",
      abs(sum(S["composition_pct"].values()) - 100.0) <= 0.05,
      str(sum(S["composition_pct"].values())))
check("gate_pass", S["gate"]["pass"] and S["n_truly_families"] >= 3)
check("jvm_control", S["jvm_control"]["pass"] is True)
check("second_parser", S["second_parser"]["agree"] ==
      S["second_parser"]["n"] == hl["denominator"])
check("audit", S["audit"]["agree"] == S["audit"]["n"] == 20 and
      all(c["manual_note"] for c in S["audit"]["cases"]))
check("truly_manifest_absent",
      all(r["manifest_multi_release_raw"] is None for r in census
          if r["class"] == "truly_unresolved"))
check("resolved_manifest_present",
      all((r["manifest_multi_release_raw"] or "").lower().endswith("true")
          for r in census if r["class"] == "resolved"))

# text numbers vs summary
for fname in ["RESULTS_SUMMARY.md", "README.md", "paper/paper.tex"]:
    text = (ROOT / fname).read_text()
    check(f"{fname}_headline", f"{hl['pct']:.2f}" in text and
          f"{hl['truly']}/{hl['denominator']}" in text.replace("\\", ""))
    for bad in ["63.11", "No sensitivity makes"]:
        check(f"{fname}_no_packaging_{bad[:6]}", bad not in text)
tex = (ROOT / "paper/paper.tex").read_text()
for token in [f"{S['dependent_repos_weighted']['pct']:.2f}",
              f"{S['fresh_2023plus']['pct']:.2f}",
              f"{S['module_info_inclusive']['pct']:.2f}"]:
    check(f"paper_token_{token}", token in tex)
check("paper_pdf_exists", (ROOT / "paper/paper.pdf").stat().st_size > 10000)
# R2 regression guards: wrong Jira links, single-upstream attribution and
# module-info direction wording must not reappear.
for fname in ["paper/paper.tex", "NOVELTY_REVIEW.md", "research/NOVELTY_REVIEW.md",
              "RESULTS_SUMMARY.md", "SPEC_FREEZE.md"]:
    text = (ROOT / fname).read_text()
    for bad in ["MSHADE-419", "MSHADE-428", "inflates the figure",
                "demonstrate inflation", "module_info_inclusive_inflated"]:
        check(f"{fname}_no_{bad[:12]}", bad not in text)
tc = [c for c in S["truly_cases"]
      if c["name"] == "org.testcontainers:testcontainers"][0]
check("testcontainers_upstream_split",
      tc["upstream_breakdown"] == {"BouncyCastle": 1191,
                                   "FastDoubleParser": 9, "SnakeYAML": 2}
      and sum(tc["upstream_breakdown"].values()) == tc["n_qualified"],
      str(tc["upstream_breakdown"]))
check("truly_upstream_presence",
      S["truly_upstream_presence"].get("FastDoubleParser") == 4 and
      S["truly_upstream_presence"].get("SnakeYAML") == 2,
      str(S["truly_upstream_presence"]))
check("jvm_leading_padded",
      S["jvm_control"]["results"].get("leading_padded") == "baseline")

r = subprocess.run([sys.executable, str(ROOT / "scripts/run_tests.py")],
                   capture_output=True, text=True)
check("tests", r.returncode == 0, r.stdout.strip().splitlines()[-1]
      if r.stdout.strip() else r.stderr[-200:])

print("ALL PASS" if not fails else f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
