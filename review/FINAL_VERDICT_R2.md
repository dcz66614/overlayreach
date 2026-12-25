# P088 OverlayReach — Gemini final review R2: PASS

- Conversation: https://gemini.google.com/app/c866eecc56553e43
- Model: Neon High (verified on screen before send)
- Date: 2026-12-24 (reply received 22:44 GMT; R1 REVISE 22:08 GMT)
- Verdict (literal): FINAL_VERDICT: PASS

## Summary (paraphrased; full text in the conversation)
All five R1 blocking items verified as substantively fixed: MSHADE-406
citation corrected and title-verified; testcontainers 1,202 overlays
split BouncyCastle 1191 / FastDoubleParser 9 / SnakeYAML 2 with
8-case table and xz/RoaringBitmap resolved upstreams restored; SPEC
Addendum 2 records the concurrency (<=24 vs frozen <=6) and no-HEAD
deviations; module-info sensitivity uniformly worded as denominator
inflation / rate dilution (18.60% -> 6.45%); parser fail-closed
(central-directory exact consumption, EOCD comment-length and ZIP64
0xFFFF checks), case-insensitive manifest lookup, strict manifest
key parsing, HTTP-200 byte accounting, leading-space JVM control.
Headline unchanged: 18.60% (8/43), 6 manual upstream families,
43/43 second-parser agreement.

## Non-blocking items raised at R2 and close-out disposition
1. `test_screen_jar_cd_outside_tail_and_long_extra` did not actually
   reach the separate-CD-fetch branch (a large pad entry raises cd_off
   and size together). Fixed at close-out: the test now monkeypatches
   `fetch.TAIL_BYTES` to 64 so the central directory genuinely starts
   before the tail window; 23 tests still pass.
2. Review-process traces in the paper ("an earlier draft wrongly
   attributed...", Ref [5] R1 note). Removed at close-out; paper
   rebuilt.
3. `truly_upstream_presence` has 8 keys vs "6 independent families"
   in prose. Mapping sentence added to RESULTS_SUMMARY.md at
   close-out (Spring/ActiveMQ merged; RoaringBitmap co-occurs only
   with FastDoubleParser in hive-exec and is not counted separately).
4. SPEC Addendum 2 wording: 43/43 second-parser agreement bounds
   misclassification of the 43 qualified artifacts, not of the 1,783
   non-qualified ones. Noted here; actual risk low (R1 already
   checked len(cd) == cd_size).

Not pushed to GitHub; public release awaits Sam's approval.
