# P088 OverlayReach — results summary

All numbers from `results/summary.json` (single source), census of the
2,000 Maven Central artifacts with the highest ecosyste.ms
dependent_repos_count, latest release each, screened 2026-12-24 by HTTP
range requests (ZIP tail + manifest only).

## Headline
**18.60% (8/43)** of artifacts
that ship a qualified multi-release overlay (versioned class with a
differing baseline twin) do not declare `Multi-Release: true`, so a
standard JVM will not select the overlay classes. Qualified overlays
are rare: 2.15% of the frame
(43/2000). This is archive structure only; baseline
classes still load and no runtime failure is claimed.

## Composition (closes to 100.00%)
| class | n | % |
|---|---|---|
| no_overlay | 1671 | 83.55% |
| no_main_jar | 169 | 8.45% |
| overlay_unqualified | 112 | 5.60% |
| resolved | 35 | 1.75% |
| truly_unresolved | 8 | 0.40% |
| parse_error | 5 | 0.25% |
| total | 2000 | 100.00% |

## Truly unresolved cases (all 8)
| rank | artifact | version | overlay classes | versions |
|---|---|---|---|---|
| 295 | org.testcontainers:testcontainers | 2.0.5 | 1202 | [9, 11, 15, 17, 21, 22] |
| 518 | com.hazelcast:hazelcast | 5.7.0 | 10 | [17, 21, 23] |
| 790 | org.apache.hive:hive-exec | 4.2.1 | 10 | [11, 17, 21, 22] |
| 793 | org.apache.activemq:activemq-all | 6.4.0 | 3 | [21, 24] |
| 919 | org.jetbrains.kotlin:kotlin-gradle-plugin | 2.5.0 | 3 | [9] |
| 1182 | org.jruby:jruby-complete | 10.1.3.1 | 2 | [21] |
| 1415 | net.datafaker:datafaker | 3.0.0 | 2 | [9] |
| 1939 | org.glassfish.tyrus.bundles:tyrus-standalone-client | 2.2.2 | 3 | [21] |

Family decomposition: 7 overlay signatures,
largest share 25.00% (Jackson
FastDoubleParser, 2 of 8 by exact signature; a third
artifact mixes fdp with RoaringBitmap ArraysShim). Manual upstream
reading gives 6 independent families: BouncyCastle, FastDoubleParser,
Spring/ActiveMQ, XZ, SnakeYAML, Jersey. Every truly case is a shaded
bundle or uber-jar whose manifest was regenerated without the flag;
every upstream original measured in the census is resolved.

## Bands and sensitivities
- Rank 1-100: 0/8
  truly; rank 101-500: 1/9;
  rank 501-1000: 4/11
  (36.36%); rank 1001-2000:
  3/15
  (20.00%). Qualified prevalence falls
  from 8.00% (top 100) to
  1.50%.
- All 8 truly cases were released in 2025-2026; fresh
  (>=2023) headline 19.51%
  (8/41).
- Dependent-repos-weighted headline
  2.68%: the unreachable overlays
  sit in mid-tail bundles, not in the most-depended-upon artifacts.
- Parse-error Manski bounds
  [16.67%, 27.08%]
  (5 parse errors, worst case all hide a
  qualified overlay).
- Module-info-inclusive calibre (any versioned entry):
  10/155
  = 6.45% — a different
  question (descriptor presence), reported only for contrast.
- Overlay classes: 1235 unreachable vs
  4074 reachable; overlay versions span
  9-25. Screening fetched 187 MB of
  2.06 GB of JAR bytes
  (9.1%).

## Controls and audit
- JVM control (OpenJDK 21): synthetic JARs identical except manifest;
  `Multi-Release: true` selects overlay-11, absent/padded/false select
  baseline. Pass: True.
- Second-parser control: full download + zipfile reclassification
  agrees 43/43.
- Manual audit: 20/20 agree (all truly
  + random 12 resolved, seed 8802, single annotator, notes in
  summary.json).
- Pilot (seed 8801, n=48): qualified 4/48;
  gate (>=3 independent families, not only stale) pass:
  True.

## Unverified
- Runtime impact per artifact (whether the overlay is required or
  merely an optimisation) is not measured.
- Frame is ecosyste.ms dependent-repos popularity at fetch time;
  artifacts beyond rank 2000 and non-Central repositories unmeasured.
- Novelty absence is a targeted search result, not proof.
- Single annotator audit; static manifest/overlay reading only.
