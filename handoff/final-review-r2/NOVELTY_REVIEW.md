# P088 OverlayReach — novelty review (2026-12-24)

Searches run 2026-12-24 (live web): JEP 238 mechanism; Maven Shade
multi-release manifest loss; empirical multi-release JAR population
studies. This is a targeted search, not a systematic review; absence
of a prior same-calibre study is a search result, not proof of
firstness, and no "first" claim is made anywhere in the package.

## Mechanism and known failure mode (not novel, and not claimed as such)
- JEP 238 (https://openjdk.org/jeps/238, read 2026-12-24) defines
  multi-release JARs: `Multi-Release: true` in the manifest main
  section (name/value case-insensitive, value unpadded), versioned
  entries under `META-INF/versions/N/` (N >= 9). Without the attribute
  only root entries are visible.
- JAR File Specification
  (https://docs.oracle.com/en/java/javase/23/docs/specs/jar/jar.html,
  read 2026-12-24) states the same selection rules.
- Maven Compiler Plugin multi-release guide
  (https://maven.apache.org/plugins/maven-compiler-plugin-4.x/multirelease.html,
  read 2026-12-24): without the flag "only the base classes are used".
  maven-jar-plugin auto-detects `META-INF/versions` and adds the
  attribute by default (detectMultiReleaseJar, since maven-jar-plugin
  3.4.0; older plugin versions need explicit manifest configuration),
  which is why directly-built MRJARs are usually
  resolved; shade/assembly/rebundle paths regenerate the manifest and
  can drop it.
- Documented real failures of exactly this mechanism: a shaded
  benchmark JAR whose manifest lacked `Multi-Release` so versioned
  Truffle classes were ignored and database start failed
  (https://youtrack.jetbrains.com/issue/YTDB-2119, read 2026-12-24);
  Maven Shade relocation of multi-release classes is a long-standing
  issue family (MSHADE-406 "relocated multi-release classes aren't
  moved to a new directory",
  https://issues.apache.org/jira/browse/MSHADE-406, re-read and
  title-verified 2026-12-24 after R1 found a wrong issue number here). A shaded google-genai JAR shipping a stray versioned
  module-info without `Multi-Release` was also reported in 2026
  (module-info is excluded from our qualified definition; cited only
  as evidence the manifest-loss mechanism is live).

## Prior population measurement
Targeted searches found Maven Central population studies of other
properties — software diversity/version usage (Benelallam et al.,
arXiv:1903.05394), JPMS module adoption and compiler configuration
(Bot, TU Delft thesis 2023, 473,352 packages; modules in 1.69% of
artifacts with an archive), packaging types (TU Delft 2023) — but no
study measuring, over a defined frame, the share of JARs with a
genuine versioned-class overlay whose manifest does not enable
multi-release selection. JPMS adoption counts (module-info presence)
are a different calibre: our overlay_unqualified class is dominated
by module-info-only JARs, and the module-info-inclusive sensitivity
in summary.json (10/155 = 6.45%) shows how that calibre inflates the
denominator and dilutes the unreachable rate.

## Contribution claimed (bounded)
1. A frame-scoped census measurement (top-2,000 dependent-repos Maven
   Central artifacts) of unreachable multi-release overlays under an
   anti-inflation definition (baseline twin + differing bytes),
   decomposed by independent overlay family so shaded copies of one
   upstream library are not sold as independent defects.
2. A range-request screening method (ZIP tail + manifest only) with
   JVM and second-parser controls, packaged as the `overlay-reach`
   CLI for single-JAR/coordinate checks.

## Risks acknowledged
- The mechanism is documented and tooling (jar tool, maven-jar-plugin
  detection) already handles single archives; the increment is the
  population measurement and family decomposition, nothing more.
- If truly_unresolved collapses to one shaded family or to stale
  artifacts, the frozen gate archives the project as NO-GO.
