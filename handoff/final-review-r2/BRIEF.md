# P088 OverlayReach — Final review R2 brief

**Think independently; do not agree with us to be agreeable
（独立思考，不要迎合）.** If this packages a documented mechanism as
a discovery, inflates 8 bundle artifacts into an ecosystem crisis, or
the qualified-overlay definition is gamed, **FAIL it （包装请 FAIL）**.
Verify facts live where you can (URL + read date); list unverified
items as unverified. If you cannot read an attachment, say so; do not
pretend you read it.

## Claim under review (unchanged from R1)
Census of the 2,000 Maven Central artifacts with the highest
ecosyste.ms dependent_repos_count (latest release each, 2026-12-24,
range-request screening of ZIP tail + manifest only). Qualified
overlay = versioned class (META-INF/versions/N, N>=9) with a differing
baseline twin; module-info never qualifies. Headline:
**18.60% (8/43)** of qualified-overlay artifacts do not declare
`Multi-Release: true`, so a standard JVM will not select their
overlay classes. Qualified prevalence 2.15% of frame; composition
closes 100.00%. Archive structure only; baseline classes still load;
no runtime failure claimed. Top 100 clean (0/8); dependent-repos
weighted 2.68%.

## R1 verdict and disposition (REVISE, 2026-12-24)
1. **Citations**: paper ref [5] MSHADE-419 and NOVELTY MSHADE-428 were
   wrong issue numbers. Both now cite MSHADE-406 ("relocated
   multi-release classes aren't moved to a new directory",
   https://issues.apache.org/jira/browse/MSHADE-406, title re-verified
   2026-12-24). verify_all now fail-closed checks the wrong numbers
   never reappear.
2. **testcontainers attribution**: re-audited the full 1,202 overlay
   path list from census.jsonl — BouncyCastle 1191, Jackson
   FastDoubleParser 9, SnakeYAML 2 (summary.json
   `truly_cases[].upstream_breakdown`, audit note corrected in
   write_audit.py). Upstream presence across the 8 truly cases is now
   computed in summary.json (`truly_upstream_presence`):
   FastDoubleParser 4/8, SnakeYAML 2/8. Paper Table 2 lists all 8
   cases with splits; xz and RoaringBitmap added to the resolved
   upstream list. Manual family count stays 6; gate still passes.
3. **Protocol deviations**: SPEC_FREEZE Addendum 2 records concurrency
   up to 24 (frozen <=6) and that no HEAD request was ever issued
   (size from Content-Range); dead head_size() removed. Pilot zstd
   guess corrected to XZ in SPEC_FREEZE.
4. **Module-info direction**: unified everywhere — counting
   descriptors inflates the denominator (43 -> 155) and dilutes the
   rate (18.60% -> 6.45%). Summary key renamed
   `module_info_inclusive_inflated` -> `module_info_inclusive`.
5. **Code**: parse_central_directory is strictly fail-closed (exact
   record consumption, record bounds, EOCD entry-count match);
   find_eocd validates comment length exactly (comment-embedded
   signatures rejected) and rejects ZIP64 0xFFFF entry counts;
   manifest attribute names with space before colon are invalid, not
   normalised; manifest lookup is case-insensitive in fetch and CLI
   (matching JarFile); HTTP-200 range fallback counts the full body
   in bytes_fetched; personal email removed from UA; family_signature
   limitation (composite signatures for multi-library uber-jars)
   documented in code, paper and RESULTS_SUMMARY, manual count is
   gate-relevant. JVM control extended with leading-space value
   variant (`Multi-Release:  true` -> baseline on OpenJDK 21).
   Tests 14 -> 23: screen_jar range path, CD-outside-tail, manifest
   extra >512B refetch, lowercase manifest, HTTP-200 accounting,
   404/429 through screen_jar, CLI --json, truncated/corrupt CD,
   EOCD comment signature, ZIP64 count sentinel. New parser re-screened
   all 8 truly artifacts live: class and qualified counts unchanged.
6. **Paper/figures**: Fig1 x-axis widened (83.55% label inside frame),
   Fig2 title pad, 8-case Table 2 added, maven-jar-plugin auto-detect
   now carries the 3.4.0/detectMultiReleaseJar premise, amsmath added
   (pre-existing \text error), 5 pages, zero overfull, pages visually
   checked.

## Controls
JVM control OpenJDK 21 (enabled selects overlay; absent / trailing-
padded / leading-padded / false select baseline); second-parser
full-download zipfile reclassification 43/43; manual audit 20/20
(single annotator, notes in summary.json, testcontainers note
corrected); 23 unit tests with source in UNIT_TEST_REPORT.md;
summary.json single source, verify_all regex-checks texts and the R2
regression guards above.

## Unverified list (ours; extend it)
- Runtime impact per artifact (required vs optimisation overlay).
- Beyond rank 2000 / non-Central repositories; ecosyste.ms popularity
  is a proxy.
- CRC-32 inequality proves bytes differ, not behaviour.
- Novelty absence: targeted search, not systematic; no "first" claim.
- Single-annotator static audit; upstream attribution is path-prefix
  reading of overlay lists, not build-file verification.
- Census records were produced by the R1 parser; R2 parser hardening
  was spot-verified live on the 8 truly cases plus the 43/43
  second-parser control, not by re-screening all 2,000.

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
