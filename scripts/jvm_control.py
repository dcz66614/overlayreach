#!/usr/bin/env python3
"""JVM positive/negative control for multi-release selection.

Builds two synthetic JARs with identical entries (baseline demo.Who
returning "baseline", META-INF/versions/11/demo/Who returning
"overlay-11", plus a Main that prints Who.who()).  The only difference
is the manifest: one declares `Multi-Release: true`, the other omits it.
Runs both on the local JDK and records which class the runtime selects.
Also runs whitespace-padded variants (`Multi-Release: true ` trailing
and `Multi-Release:  true` leading, i.e. two spaces after the colon).
"""
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "research" / "jvm-control"

WHO = """package demo;
public class Who { public static String who() { return "%s"; } }
"""
MAIN = """package demo;
public class Main {
    public static void main(String[] args) { System.out.println(Who.who()); }
}
"""


def run(*cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise SystemExit(f"{cmd} failed: {r.stderr}")
    return r.stdout.strip()


def build_jar(path, manifest_lines, baseline, overlay, main_cls):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("META-INF/MANIFEST.MF",
                   "\r\n".join(manifest_lines) + "\r\n\r\n")
        z.writestr("demo/Who.class", baseline)
        z.writestr("demo/Main.class", main_cls)
        z.writestr("META-INF/versions/11/demo/Who.class", overlay)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "Who.java").write_text(WHO % "baseline")
    (WORK / "Main.java").write_text(MAIN)
    run("javac", "--release", "8", "-d", str(WORK / "base"),
        str(WORK / "Who.java"), str(WORK / "Main.java"))
    (WORK / "Who.java").write_text(WHO % "overlay-11")
    run("javac", "--release", "11", "-d", str(WORK / "overlay"),
        str(WORK / "Who.java"))
    baseline = (WORK / "base/demo/Who.class").read_bytes()
    main_cls = (WORK / "base/demo/Main.class").read_bytes()
    overlay = (WORK / "overlay/demo/Who.class").read_bytes()
    variants = {
        "enabled": ["Manifest-Version: 1.0", "Multi-Release: true"],
        "absent": ["Manifest-Version: 1.0"],
        "padded": ["Manifest-Version: 1.0", "Multi-Release: true "],
        "leading_padded": ["Manifest-Version: 1.0", "Multi-Release:  true"],
        "false": ["Manifest-Version: 1.0", "Multi-Release: false"],
    }
    results = {}
    for name, lines in variants.items():
        jar = WORK / f"control-{name}.jar"
        build_jar(jar, lines, baseline, overlay, main_cls)
        results[name] = run("java", "-cp", str(jar), "demo.Main")
        print(name, "->", results[name])
    version = subprocess.run(["java", "-version"], capture_output=True,
                             text=True).stderr.splitlines()[0]
    out = {"jdk": version, "results": results,
           "expected": {"enabled": "overlay-11", "absent": "baseline",
                        "padded": "baseline", "leading_padded": "baseline",
                        "false": "baseline"}}
    out["pass"] = results == out["expected"]
    (ROOT / "results" / "jvm_control.json").write_text(
        json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    sys.exit(0 if out["pass"] else 1)


if __name__ == "__main__":
    main()
