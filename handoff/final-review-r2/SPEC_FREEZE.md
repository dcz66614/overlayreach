# P088 OverlayReach — SPEC_FREEZE (frozen 2026-12-24, before census)

## Numbering note
Proposed as "P086" by the 2026-12-24 dot ideation round; P086
(exedelta) and P087 (DeclMapReach, frozen in parallel) were already
taken, so OverlayReach takes P088. No earlier project folder is touched.

## Question
Among popular Maven Central artifacts whose main JAR ships a genuine
multi-release overlay (versioned classes that differ from their baseline
twins), what share omit the manifest declaration that makes a standard
JVM select those overlay classes, so the overlay is present but
unreachable through standard multi-release selection?

This measures archive structure only. It does **not** claim the library
fails at runtime: baseline classes still load, and the consequence is
that newer-JDK code paths (performance, newer APIs) silently never run,
or, for libraries that require the overlay, a downstream failure the
maintainer did not intend. Every headline statement must carry that
scope.

## Mechanism (live-verified 2026-12-24)
JEP 238 (https://openjdk.org/jeps/238, read 2026-12-24): a
multi-release JAR declares `Multi-Release: true` in the main section of
`META-INF/MANIFEST.MF`; the attribute name and value are
case-insensitive, but the value must have no preceding or trailing
whitespace. Versioned entries live under `META-INF/versions/N/`
(N = {1-9}{0-9}*, N >= 9; other directories are ignored). Without the
attribute, only root entries are visible. The JAR File Specification
(https://docs.oracle.com/en/java/javase/23/docs/specs/jar/jar.html,
read 2026-12-24) states the same. Maven Compiler Plugin docs
(https://maven.apache.org/plugins/maven-compiler-plugin-4.x/multirelease.html,
read 2026-12-24): "With the `Multi-Release: true` flag in the
`MANIFEST.MF` file, the Java runtime will also look inside
`META-INF/versions` for version specific classes, otherwise only the
base classes are used."

## Pilot and gate
Pilot: stratified random sample, seed 8801, 12 artifacts from each rank
band 1-100 / 101-500 / 501-1000 / 1001-2000 (n=48), screened by the
frozen rules below. Result: qualified overlay 4/48 (8.3%),
truly_unresolved 1/4 (one independent family: shaded XZ classes in
kotlin-gradle-plugin; first guessed as zstd, corrected on audit),
resolved 3/4, overlay_unqualified 3, no_overlay
35, no_main_jar 5 (HTTP 404: pom/aar packaging), parse_error 1
(gwt-servlet main "jar" is POM XML, not a ZIP).

Gate (fixed before census): run the census; the population claim stands
only if the census truly_unresolved set spans **at least 3 independent
overlay families** (family = sorted simple class names of qualified
overlays; shaded copies of one upstream library share a signature) and
is not confined to stale artifacts (latest release before 2023). If the
gate fails, archive as NO-GO with the pilot+census evidence and keep
only the CLI. Targeted known cases (jackson-core resolved,
parquet-hadoop-bundle truly_unresolved) never enter any rate.

## Frame and census
Frame: the 2,000 Maven Central artifacts with the highest
dependent_repos_count in the ecosyste.ms registry index
(repo1.maven.org), fetched 2026-12-24, snapshotted in
`data/frame.json` (SHA-256 recorded in summary.json) with rank, name,
dependent counts, latest_release_number and its publication date. The
version measured is the frame's latest release. This is a
popularity frame of headline artifacts, not all of Maven Central;
every claim is scoped to it.

Census: every frame artifact's main JAR
(`repo1.maven.org/maven2/<group path>/<artifact>/<version>/<artifact>-<version>.jar`)
is screened by HTTP range requests only: HEAD, the ZIP tail (EOCD +
central directory), and the manifest entry. Whole JARs are never
downloaded for screening. Concurrency <= 6; HTTP 429 is a hard stop.
No artifact code is executed.

## Classification (anti-inflation)
- **Qualified overlay**: at least one entry
  `META-INF/versions/N/<path>.class` with N >= 9 (N in {1-9}{0-9}*),
  whose baseline `<path>.class` exists in the same archive and whose
  CRC-32 differs from the baseline's. `module-info.class` never
  qualifies (no baseline twin; module descriptors are a separate
  mechanism). Identical-byte copies, versioned resources, nested JARs
  and N < 9 directories never qualify.
- **truly_unresolved**: qualified overlay and the manifest main section
  does not effectively declare `Multi-Release: true` (absent manifest,
  absent attribute, other value, or whitespace-padded value).
- **resolved**: qualified overlay and effective declaration present.
- **overlay_unqualified**: versioned class entries exist but none
  qualified (module-info only, no baseline twin, identical bytes).
- **no_overlay**: no versioned class entries.
- **no_main_jar**: main JAR URL returns HTTP 404 (pom/aar packaging).
- **parse_error / fetch_error**: archive unreadable by the range parser
  (incl. ZIP64, fail-closed) or network failure; never counted as
  defects, excluded from the headline denominator, bounded by
  sensitivity.

Headline = truly_unresolved / (truly_unresolved + resolved), an exact
census ratio over the frame (no sampling interval). Composition over
all 2,000 frame artifacts must close to 100%.

## Planned analyses (frozen)
1. Headline + composition + qualified prevalence over the frame.
2. Family decomposition of truly_unresolved (independent families,
   largest-family share) and of resolved.
3. Rank bands (1-100 / 101-500 / 501-1000 / 1001-2000), release-year
   bands, overlay version N distribution, overlay class counts.
4. Sensitivities: (a) stale-excluded (latest release >= 2023);
   (b) fetch/parse-error Manski bounds on the headline;
   (c) module-info-inclusive calibre (any versioned entry counts as
   qualified) shown only for contrast -- it inflates the denominator
   and dilutes the unreachable rate -- never as headline;
   (d) dependent-repos-weighted headline.
5. Manual audit: every truly_unresolved case plus a random sample of
   resolved cases (seed 8802), true per-case reading of the manifest
   line, overlay paths and publisher, independent manual notes, single
   annotator disclosed. Audit notes embedded in summary.json.
6. Controls: (i) JVM positive/negative control — synthetic JARs with
   and without `Multi-Release: true`, run on OpenJDK 21, showing which
   class the runtime selects; (ii) second-parser control — full
   download + Python `zipfile` reclassification of every
   truly_unresolved and resolved JAR, compared with the range parser.
7. CLI `overlay-reach`: check a local JAR file or a Maven coordinate;
   exit 1 iff truly_unresolved, 0 otherwise classified, 2 on
   fetch/parse failure. No silent fallback.

## summary.json single source
Every number in the paper, RESULTS_SUMMARY, README and figure captions
comes from `results/summary.json`; verify_all regex-checks the texts
against it and recomputes the headline from `data/census.jsonl`.

## Addendum (2026-12-24, during census)
Two frame rows (jjwt-impl, hsqldb) had null latest_release_number in
ecosyste.ms; their versions were resolved from Maven Central
maven-metadata.xml <release> (0.13.0, 2.7.4) and screened by the same
rules, recorded with version_source="maven-metadata.xml".

## Addendum 2 (2026-12-24, R1 review: protocol deviations recorded late)
Two execution details deviated from the frozen screening spec above and
were not recorded in the first addendum; Gemini R1 caught both. They do
not change classification rules, the frame, or any count, but the
deviation is recorded here for traceability:
- Concurrency: frozen at <= 6; final census runs used up to 24 workers
  (paper Section 3 states this). HTTP 429 remained a hard stop and was
  never triggered.
- HEAD request: the frozen spec listed HEAD + ZIP tail + manifest; the
  implemented screen_jar never issued HEAD -- total size came from the
  suffix range response's Content-Range header. The unused head_size()
  helper was removed in R2 so code and spec agree.
R2 also tightened the parsers without changing census definitions:
central-directory parsing is now strictly fail-closed (exact record
consumption + EOCD entry-count match), EOCD lookup validates comment
length and rejects ZIP64 entry-count sentinels, manifest lookup is
case-insensitive (matching JarFile), and malformed attribute names
(space before colon) are not normalised. Census records were produced
by the R1 parser; the second-parser control (43/43) and the unchanged
headline bound the impact of these hardenings to archives that would
previously have been misread, none of which occur among the 43
qualified cases.
