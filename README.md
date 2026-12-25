# OverlayReach (P088)

Audit whether a JAR's multi-release overlay classes are actually
reachable: a qualified overlay (`META-INF/versions/N/...` class with a
differing baseline twin) only runs when the manifest main section
declares `Multi-Release: true` (JEP 238). Shaded bundles and uber-jars
often regenerate the manifest and drop the flag, silently disabling
the newer-JDK code paths they ship.

Census result (2026-12-24): among the 2,000 most-depended-upon Maven
Central artifacts, 43 ship a qualified overlay and
**18.60% (8/43)** of those do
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
