# P088 OverlayReach — Gemini final review R1: REVISE

- Conversation: https://gemini.google.com/app/c866eecc56553e43
- Model: Neon High (verified on screen before send)
- Date: 2026-12-24 (reply received 22:08 GMT)
- Verdict (literal): FINAL_VERDICT: REVISE

## Blocking findings (paraphrased; full text in the conversation)
1. Two "read 2026-12-24" Jira links pointed at unrelated issues
   (MSHADE-419 in paper, MSHADE-428 in NOVELTY_REVIEW); the real
   multi-release relocation issue is MSHADE-406.
2. testcontainers attribution wrong: its 1,202 qualified overlays are
   not all BouncyCastle — summary.json's own family signature shows
   Jackson FastDoubleParser and SnakeYAML classes too. FastDoubleParser
   is in 4/8 truly cases (not 3/8), SnakeYAML in 2/8 (not 1/8).
3. Unrecorded protocol deviations from SPEC_FREEZE: concurrency up to
   24 (frozen <=6) and no HEAD request (head_size dead code), neither
   in the addendum.
4. Module-info sensitivity direction contradicted itself: paper said
   dilute, NOVELTY/SPEC/summary key said inflate.
5. Code defects: central-directory parser not fail-closed on truncated
   tail; EOCD lacked comment-length and ZIP64 entry-count checks;
   manifest name strip() accepted "Multi-Release : true"; manifest
   lookup case-sensitive (JarFile is not); HTTP-200 range fallback
   undercounted bytes; personal email in UA; tests covered dead
   head_size instead of screen_jar; family_signature inflates family
   count for multi-library uber-jars.
Plus: Fig1 83.55% label clipped, Fig2 title tight, no 8-case table,
xz/RoaringBitmap resolved upstreams omitted, maven-jar-plugin
auto-detect needs the 3.4.0 version premise, pilot zstd guess in
SPEC_FREEZE uncorrected, leading-space value untested on JVM.

## R2 disposition
All items addressed; see handoff/final-review-r2/BRIEF.md for the
item-by-item mapping. Headline unchanged: 18.60% (8/43).
