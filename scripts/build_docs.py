#!/usr/bin/env python3
"""Generate RESULTS_SUMMARY.md, README.md, UNIT_TEST_REPORT.md from summary."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
s = json.loads((ROOT / "results/summary.json").read_text())
hl, comp, counts = s["headline"], s["composition_pct"], s["counts"]


def truly_table():
    rows = ["| rank | artifact | version | overlay classes | versions | upstream split |",
            "|---|---|---|---|---|---|"]
    for c in s["truly_cases"]:
        split = ", ".join(f"{u} {n}" for u, n in
                          c["upstream_breakdown"].items())
        rows.append(f"| {c['rank']} | {c['name']} | {c['version']} | "
                    f"{c['n_qualified']} | {c['versions']} | {split} |")
    return "\n".join(rows)


results = f"""# P088 OverlayReach — results summary

All numbers from `results/summary.json` (single source), census of the
2,000 Maven Central artifacts with the highest ecosyste.ms
dependent_repos_count, latest release each, screened 2026-12-24 by HTTP
range requests (ZIP tail + manifest only).

## Headline
**{hl['pct']:.2f}% ({hl['truly']}/{hl['denominator']})** of artifacts
that ship a qualified multi-release overlay (versioned class with a
differing baseline twin) do not declare `Multi-Release: true`, so a
standard JVM will not select the overlay classes. Qualified overlays
are rare: {s['qualified_prevalence_pct']:.2f}% of the frame
({hl['denominator']}/2000). This is archive structure only; baseline
classes still load and no runtime failure is claimed.

## Composition (closes to 100.00%)
| class | n | % |
|---|---|---|
| no_overlay | {counts['no_overlay']} | {comp['no_overlay']:.2f}% |
| no_main_jar | {counts['no_main_jar']} | {comp['no_main_jar']:.2f}% |
| overlay_unqualified | {counts['overlay_unqualified']} | {comp['overlay_unqualified']:.2f}% |
| resolved | {counts['resolved']} | {comp['resolved']:.2f}% |
| truly_unresolved | {counts['truly_unresolved']} | {comp['truly_unresolved']:.2f}% |
| parse_error | {counts['parse_error']} | {comp['parse_error']:.2f}% |
| total | 2000 | 100.00% |

## Truly unresolved cases (all {hl['truly']})
{truly_table()}

Family decomposition: {s['n_truly_families']} exact overlay signatures,
largest share {s['largest_truly_family_share_pct']:.2f}% (2 of
{hl['truly']}). The automatic signature concatenates all overlay simple
names in a JAR, so multi-library uber-jars get composite signatures and
the signature count can overstate independence; the gate-relevant count
is the manual upstream reading: 6 independent families (BouncyCastle,
FastDoubleParser, Spring/ActiveMQ, XZ, SnakeYAML, Jersey; the
`truly_upstream_presence` map has 8 keys because Spring and ActiveMQ
are listed separately there and RoaringBitmap, which only co-occurs
with FastDoubleParser in hive-exec, is not counted as a separate
family). By upstream
presence across the {hl['truly']} truly cases
(`truly_upstream_presence` in summary.json): FastDoubleParser appears
in {s['truly_upstream_presence']['FastDoubleParser']} artifacts,
SnakeYAML in {s['truly_upstream_presence']['SnakeYAML']},
BouncyCastle in {s['truly_upstream_presence']['BouncyCastle']} (1191 of
testcontainers' 1202 overlays; the rest are 9 FastDoubleParser and 2
SnakeYAML). Every truly case is a shaded bundle or uber-jar whose
manifest was regenerated without the flag; every upstream original
measured in the census (bcprov, jackson-core, spring-core,
activemq-broker, snakeyaml, jersey-common, xz, RoaringBitmap) is
resolved.

## Bands and sensitivities
- Rank 1-100: {s['bands']['1-100']['truly']}/{s['bands']['1-100']['denominator']}
  truly; rank 101-500: {s['bands']['101-500']['truly']}/{s['bands']['101-500']['denominator']};
  rank 501-1000: {s['bands']['501-1000']['truly']}/{s['bands']['501-1000']['denominator']}
  ({s['bands']['501-1000']['pct']:.2f}%); rank 1001-2000:
  {s['bands']['1001-2000']['truly']}/{s['bands']['1001-2000']['denominator']}
  ({s['bands']['1001-2000']['pct']:.2f}%). Qualified prevalence falls
  from {s['bands']['1-100']['qualified_pct_of_band']:.2f}% (top 100) to
  {s['bands']['1001-2000']['qualified_pct_of_band']:.2f}%.
- All {hl['truly']} truly cases were released in 2025-2026; fresh
  (>=2023) headline {s['fresh_2023plus']['pct']:.2f}%
  ({s['fresh_2023plus']['truly']}/{s['fresh_2023plus']['denominator']}).
- Dependent-repos-weighted headline
  {s['dependent_repos_weighted']['pct']:.2f}%: the unreachable overlays
  sit in mid-tail bundles, not in the most-depended-upon artifacts.
- Parse-error Manski bounds
  [{s['manski_bounds']['low_pct']:.2f}%, {s['manski_bounds']['high_pct']:.2f}%]
  ({s['manski_bounds']['errors']} parse errors, worst case all hide a
  qualified overlay).
- Module-info-inclusive calibre (any versioned entry):
  {s['module_info_inclusive']['truly']}/{s['module_info_inclusive']['denominator']}
  = {s['module_info_inclusive']['pct']:.2f}% — counting descriptors
  inflates the denominator ({hl['denominator']} ->
  {s['module_info_inclusive']['denominator']}) and so dilutes the
  unreachable rate; reported only for contrast.
- Overlay classes: {s['overlay_classes_truly']} unreachable vs
  {s['overlay_classes_resolved']} reachable; overlay versions span
  9-25. Screening fetched {s['bytes_fetched_total']/1e6:.0f} MB of
  {s['jar_bytes_total']/1e9:.2f} GB of JAR bytes
  ({100*s['bytes_fetched_total']/s['jar_bytes_total']:.1f}%).

## Controls and audit
- JVM control (OpenJDK 21): synthetic JARs identical except manifest;
  `Multi-Release: true` selects overlay-11, absent/trailing-padded/
  leading-padded/false select baseline. Pass: {s['jvm_control']['pass']}.
- Second-parser control: full download + zipfile reclassification
  agrees {s['second_parser']['agree']}/{s['second_parser']['n']}.
- Manual audit: {s['audit']['agree']}/{s['audit']['n']} agree (all truly
  + random 12 resolved, seed 8802, single annotator, notes in
  summary.json).
- Pilot (seed 8801, n=48): qualified {s['pilot']['qualified']}/48;
  gate (>=3 independent families, not only stale) pass:
  {s['gate']['pass']}.

## Unverified
- Runtime impact per artifact (whether the overlay is required or
  merely an optimisation) is not measured.
- Frame is ecosyste.ms dependent-repos popularity at fetch time;
  artifacts beyond rank 2000 and non-Central repositories unmeasured.
- Novelty absence is a targeted search result, not proof.
- Single annotator audit; static manifest/overlay reading only.
"""
(ROOT / "RESULTS_SUMMARY.md").write_text(results)

readme = f"""# OverlayReach (P088)

Audit whether a JAR's multi-release overlay classes are actually
reachable: a qualified overlay (`META-INF/versions/N/...` class with a
differing baseline twin) only runs when the manifest main section
declares `Multi-Release: true` (JEP 238). Shaded bundles and uber-jars
often regenerate the manifest and drop the flag, silently disabling
the newer-JDK code paths they ship.

Census result (2026-12-24): among the 2,000 most-depended-upon Maven
Central artifacts, {hl['denominator']} ship a qualified overlay and
**{hl['pct']:.2f}% ({hl['truly']}/{hl['denominator']})** of those do
not declare `Multi-Release: true`. See `RESULTS_SUMMARY.md` and
`paper/paper.pdf`. Archive structure only — baseline classes still
load; no runtime failure is claimed for any artifact.

## CLI
```
overlay-reach path/to.jar
overlay-reach org.apache.parquet:parquet-hadoop-bundle:1.18.2
overlay-reach --json com.h2database:h2:2.6.260
```
Exit 1 iff truly_unresolved, 0 otherwise classified, 2 on
fetch/parse failure. Coordinate checks use HTTP range requests
(ZIP tail + manifest), never a full JAR download.

## Layout
- `src/overlay_reach/` — core classification, range fetch, CLI
- `scripts/` — frame fetch, pilot/census screen, analyze, audit,
  JVM + second-parser controls, figures, verify, packaging
- `data/` — frame snapshot, pilot and census records
- `results/summary.json` — single source for every reported number
- `SPEC_FREEZE.md` — frozen definitions, gate, addenda

MIT licence. No artifact code was executed; screening read only ZIP
central directories and manifests.
"""
(ROOT / "README.md").write_text(readme)

# unit test report with embedded source
r = subprocess.run([sys.executable, str(ROOT / "scripts/run_tests.py")],
                   capture_output=True, text=True)
log = "\n".join(l for l in r.stdout.splitlines()
                if l.startswith(("PASS", "FAIL")) or "passed" in l)
parts = ["# Unit test report\n", "```\n" + log + "\n```\n"]
for f in sorted((ROOT / "tests").glob("test_*.py")):
    parts.append(f"## {f.name}\n\n```python\n{f.read_text()}```\n")
(ROOT / "UNIT_TEST_REPORT.md").write_text("\n".join(parts))
print("docs done", log.splitlines()[-1])
