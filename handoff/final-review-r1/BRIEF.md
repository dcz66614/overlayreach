# P088 OverlayReach — Final review R1 brief

**Think independently; do not agree with us to be agreeable
（独立思考，不要迎合）.** If this packages a documented mechanism as
a discovery, inflates 8 bundle artifacts into an ecosystem crisis, or
the qualified-overlay definition is gamed, **FAIL it （包装请 FAIL）**.
Verify facts live where you can (URL + read date); list unverified
items as unverified. If you cannot read an attachment, say so; do not
pretend you read it.

## Claim under review
Census of the 2,000 Maven Central artifacts with the highest
ecosyste.ms dependent_repos_count (latest release each, 2026-12-24,
range-request screening of ZIP tail + manifest only). Qualified
overlay = versioned class (META-INF/versions/N, N>=9) with a differing
baseline twin; module-info never qualifies. Headline:
**18.60% (8/43)** of qualified-overlay artifacts do not declare
`Multi-Release: true`, so a standard JVM will not select their
overlay classes. Qualified prevalence 2.15% of frame; composition
closes 100.00% (no_overlay 83.55 / no_main_jar 8.45 /
overlay_unqualified 5.60 / resolved 1.75 / truly 0.40 / parse_error
0.25). Archive structure only; baseline classes still load; no
runtime failure claimed.

## Anti-packaging disclosures (check we honour them everywhere)
- Top 100 artifacts are clean (0/8); dependent-repos-weighted rate
  is 2.68%, not 18.60%. Exposure is mid-tail bundles.
- All 8 truly cases are shaded bundles/uber-jars; every upstream
  original in the census is resolved. 7 overlay signatures, largest
  family 25.00% (Jackson FastDoubleParser); 6 manual upstream
  families. Frozen gate (>=3 families, not only stale) passes; all 8
  released 2025-2026, fresh headline 19.51% (8/41).
- Module-info-inclusive calibre is 6.45% (10/155), reported as
  contrast. Parse-error Manski bounds [16.67%, 27.08%].
- Pilot (seed 8801, n=48): qualified 4/48, truly 1/4; pilot numbers
  never enter the headline. Targeted known cases (jackson-core
  resolved, parquet-hadoop-bundle truly) are outside the frame rates.
- Numbering: proposed as P086, renumbered P088 (P086/P087 taken).

## Controls
JVM control on OpenJDK 21 (synthetic JARs: enabled selects overlay,
absent/padded/false select baseline); second-parser full-download
zipfile reclassification 43/43 agree; manual audit 20/20 (all truly +
random 12 resolved, seed 8802, single annotator, notes in
summary.json); 14 unit tests with source embedded in
UNIT_TEST_REPORT.md; summary.json is the single source and
verify_all regex-checks texts against it.

## Unverified list (ours; extend it)
- Runtime impact per artifact (required vs optimisation overlay).
- Beyond rank 2000 / non-Central repositories; ecosyste.ms popularity
  is a proxy and its latest-version field needed a 2-row Central
  metadata correction (disclosed in SPEC_FREEZE addendum).
- CRC-32 inequality proves bytes differ, not behaviour.
- Novelty absence: targeted search, not systematic; no "first" claim.
- Single-annotator static audit; no live-page verification.

## Attachments (10)
paper.pdf, paper.tex, RESULTS_SUMMARY.md, summary.json,
SPEC_FREEZE.md, NOVELTY_REVIEW.md, UNIT_TEST_REPORT.md, core.py,
cli.py, fetch.py.

## Verdict format (literal)
End with exactly one line:
FINAL_VERDICT: PASS
or FINAL_VERDICT: REVISE
or FINAL_VERDICT: FAIL
followed by your reasons. PASS means the package may proceed as-is.

请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。
