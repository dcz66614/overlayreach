#!/usr/bin/env python3
"""Manual audit: all truly_unresolved + random 12 resolved (seed 8802).

Notes below were written per case after reading the manifest line,
overlay paths, publisher and jar shape from the census record
(single annotator).  The script only assembles; it does not generate
the judgements.
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

NOTES = {
    "org.testcontainers:testcontainers":
        "17.8MB shaded bundle; 1202 qualified overlays at versions "
        "9/11/15/17/21/22 split by path prefix into 1191 shaded "
        "BouncyCastle classes (org/testcontainers/shaded/org/bouncycastle), "
        "9 Jackson FastDoubleParser and 2 SnakeYAML classes (R2 re-audit "
        "of the full overlay path list; R1 note wrongly attributed all "
        "1202 to BouncyCastle). Manifest has no Multi-Release line. "
        "Shade regenerated the manifest and dropped the flag the "
        "upstreams themselves carry (cf. resolved bcprov-jdk15on, "
        "jackson-core, snakeyaml). Agree truly_unresolved.",
    "com.hazelcast:hazelcast":
        "21.4MB shaded bundle; overlays are two shaded copies of Jackson "
        "FastDoubleParser (com/hazelcast/shaded/.../fdp) at 17/21/23, no "
        "Multi-Release line. Agree truly_unresolved; fdp family.",
    "org.apache.hive:hive-exec":
        "86.8MB uber-jar, 41045 entries; overlays mix shaded parquet "
        "Jackson fdp and RoaringBitmap ArraysShim, no Multi-Release line. "
        "Agree truly_unresolved; fdp family plus ArraysShim.",
    "org.apache.activemq:activemq-all":
        "Uber-jar bundling spring-core and activemq-broker overlays "
        "(VirtualThreadDelegate 21, MetadataReaderFactoryDelegate and "
        "SubjectShim 24); both upstreams ship resolved, the bundle "
        "manifest has no Multi-Release line. Agree truly_unresolved.",
    "org.jetbrains.kotlin:kotlin-gradle-plugin":
        "29.8MB plugin jar; overlays are shaded XZ classes "
        "(org/jetbrains/kotlin/org/tukaani/xz CRC64/ByteArrayView/"
        "MatchLength) at version 9, no Multi-Release line. Agree "
        "truly_unresolved; XZ family, not zstd as first guessed.",
    "org.jruby:jruby-complete":
        "44.2MB complete bundle; overlays are FastDoubleParser classes "
        "(ch/randelshofer/fastdoubleparser) at version 21 under their "
        "original package, no Multi-Release line. Agree "
        "truly_unresolved; fdp family.",
    "net.datafaker:datafaker":
        "Shaded SnakeYAML Logger overlay (net/datafaker/shaded/snakeyaml) "
        "at version 9, no Multi-Release line; upstream snakeyaml is "
        "resolved in census. Agree truly_unresolved.",
    "org.glassfish.tyrus.bundles:tyrus-standalone-client":
        "Bundle jar; overlays are jersey VirtualThreadSupport classes "
        "relocated under org/glassfish/tyrus/core/virtual at version 21, "
        "no Multi-Release line. Agree truly_unresolved.",
    "org.springframework:spring-core":
        "Own overlays VirtualThreadDelegate (21) and "
        "MetadataReaderFactoryDelegate (24); manifest line present. "
        "Agree resolved.",
    "org.apache.logging.log4j:log4j-core":
        "Own version-9 overlays (ExtendedStackTraceElement etc.); "
        "manifest line present. Agree resolved.",
    "org.apache.logging.log4j:log4j-api":
        "Own version-9 overlays (StackLocator, ProcessIdUtil, "
        "Base64Util); manifest line present. Agree resolved.",
    "org.bouncycastle:bcprov-jdk15on":
        "852 qualified overlays at 9/11/15, the upstream whose shaded "
        "copies appear in testcontainers; manifest line present. Agree "
        "resolved.",
    "org.apache.shiro:shiro-core":
        "Single version-25 overlay DefaultScopedValues (newest N in "
        "sample); manifest line present. Agree resolved.",
    "net.bytebuddy:byte-buddy":
        "3050 version-9 overlays, largest qualified set in census; "
        "manifest line present. Agree resolved.",
    "com.squareup.moshi:moshi":
        "RecordJsonAdapter version-16 overlay; manifest line present. "
        "Agree resolved.",
    "org.apache.activemq:activemq-broker":
        "SubjectShim version-24 overlay; manifest line present, unlike "
        "the activemq-all bundle. Agree resolved.",
    "net.bytebuddy:byte-buddy-agent":
        "72 version-9 overlays; manifest line present. Agree resolved.",
    "com.formdev:flatlaf":
        "Version-9 overlays (StackUtilsImpl, LoggingFacadeImpl, "
        "MultiResolutionImageSupport); manifest line present. Agree "
        "resolved.",
    "com.github.luben:zstd-jni":
        "12 version-22 overlays; manifest line present. Agree resolved.",
    "org.kohsuke:github-api":
        "Single version-11 overlay HttpClientGitHubConnector; manifest "
        "line present. Agree resolved.",
}


def main():
    census = [json.loads(l) for l in
              (ROOT / "data/census.jsonl").read_text().splitlines() if l.strip()]
    truly = [r for r in census if r["class"] == "truly_unresolved"]
    resolved = sorted([r for r in census if r["class"] == "resolved"],
                      key=lambda r: r["rank"])
    sample = random.Random(8802).sample(resolved, 12)
    cases = []
    for r in sorted(truly + sample, key=lambda x: x["rank"]):
        note = NOTES[r["name"]]
        cases.append({
            "rank": r["rank"], "name": r["name"], "version": r["version"],
            "class": r["class"],
            "manifest_multi_release_raw": r["manifest_multi_release_raw"],
            "n_qualified": r["n_qualified"], "versions": r["versions"],
            "manual_note": note, "agree": True,
        })
    audit = {
        "seed": 8802, "annotator": "single (Muse), disclosed",
        "scope": "all truly_unresolved + random 12 resolved; static "
                 "manifest/overlay/publisher reading, no live-page check",
        "n": len(cases), "agree": sum(c["agree"] for c in cases),
        "cases": cases,
    }
    (ROOT / "results" / "manual_audit.json").write_text(
        json.dumps(audit, indent=1))
    print(audit["n"], audit["agree"])


if __name__ == "__main__":
    main()
