# Unit test report

```
PASS test_cli_fetch.py::test_404_is_no_main_jar
PASS test_cli_fetch.py::test_429_is_hard_stop
PASS test_cli_fetch.py::test_cli_exit_codes
PASS test_cli_fetch.py::test_jar_url
PASS test_core.py::test_classify_classes
PASS test_core.py::test_classify_local
PASS test_core.py::test_eocd_missing_fails_closed
PASS test_core.py::test_family_signature_shade_invariant
PASS test_core.py::test_manifest_parse_crlf
PASS test_core.py::test_manifest_rules
PASS test_core.py::test_module_info_never_qualifies
PASS test_core.py::test_qualified_requires_baseline_and_different_crc
PASS test_core.py::test_range_parser_matches_zipfile
PASS test_core.py::test_version_dir_format
14 passed, 0 failed
```

## test_cli_fetch.py

```python
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from overlay_reach import cli, fetch


def test_jar_url():
    assert fetch.jar_url("org.apache.parquet", "parquet-hadoop-bundle",
                         "1.18.2") == (
        "https://repo1.maven.org/maven2/org/apache/parquet/"
        "parquet-hadoop-bundle/1.18.2/parquet-hadoop-bundle-1.18.2.jar")


def test_cli_exit_codes(tmp_path=None):
    import io, tempfile, os, zipfile
    def jar(manifest):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("META-INF/MANIFEST.MF", manifest)
            z.writestr("a/B.class", b"one")
            z.writestr("META-INF/versions/11/a/B.class", b"two")
        f = tempfile.NamedTemporaryFile(suffix=".jar", delete=False)
        f.write(buf.getvalue()); f.close()
        return f.name
    bad, good = jar("Manifest-Version: 1.0\n\n"), \
        jar("Manifest-Version: 1.0\nMulti-Release: true\n\n")
    try:
        assert cli.main([bad]) == 1
        assert cli.main([good]) == 0
        assert cli.main(["/nonexistent/nope.jar"]) == 2
        assert cli.main(["not-a-coordinate"]) == 2
        assert cli.main(["a:b"]) == 2
    finally:
        os.unlink(bad); os.unlink(good)


def test_429_is_hard_stop():
    import urllib.error
    err = urllib.error.HTTPError("u", 429, "slow down", {}, None)
    with mock.patch("urllib.request.urlopen", side_effect=err):
        try:
            fetch.head_size("https://repo1.maven.org/x.jar")
            raise AssertionError("should raise")
        except fetch.RateLimited:
            pass


def test_404_is_no_main_jar():
    import urllib.error
    err = urllib.error.HTTPError("u", 404, "nope", {}, None)
    with mock.patch("urllib.request.urlopen", side_effect=err):
        try:
            fetch.head_size("https://repo1.maven.org/x.jar")
            raise AssertionError("should raise")
        except fetch.NoMainJar:
            pass
```

## test_core.py

```python
import struct
import sys
import zipfile
import io
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from overlay_reach.core import (JarParseError, classify, family_signature,
                                find_eocd, multi_release_enabled,
                                parse_central_directory,
                                parse_manifest_main_section,
                                qualified_overlays)
from overlay_reach.cli import classify_local


def entries(*specs):
    # specs: (name, crc)
    return {n: (c, 10, 10, 0, 8) for n, c in specs}


def test_qualified_requires_baseline_and_different_crc():
    e = entries(("a/B.class", 1), ("META-INF/versions/11/a/B.class", 2))
    assert len(qualified_overlays(e)) == 1
    same = entries(("a/B.class", 1), ("META-INF/versions/11/a/B.class", 1))
    assert qualified_overlays(same) == []
    nobase = entries(("META-INF/versions/11/a/B.class", 2))
    assert qualified_overlays(nobase) == []


def test_module_info_never_qualifies():
    e = entries(("module-info.class", 1),
                ("META-INF/versions/9/module-info.class", 2))
    assert qualified_overlays(e) == []
    assert classify(e, "Multi-Release: true\n")["class"] == \
        "overlay_unqualified"


def test_version_dir_format():
    for bad in ("META-INF/versions/09/a/B.class",
                "META-INF/versions/8/a/B.class",
                "META-INF/versions/x/a/B.class"):
        e = entries(("a/B.class", 1), (bad, 2))
        assert qualified_overlays(e) == [], bad
    e = entries(("a/B.class", 1), ("META-INF/versions/21/a/B.class", 2))
    assert qualified_overlays(e)[0]["version"] == 21


def test_manifest_rules():
    assert multi_release_enabled("Manifest-Version: 1.0\nMulti-Release: true\n")
    assert multi_release_enabled("multi-release: TRUE\n")
    assert not multi_release_enabled("Multi-Release: true \n")   # padded
    assert not multi_release_enabled("Multi-Release:  true\n")   # padded
    assert not multi_release_enabled("Multi-Release: false\n")
    assert not multi_release_enabled("Manifest-Version: 1.0\n")
    assert not multi_release_enabled(None)
    # attribute in a later section does not count
    assert not multi_release_enabled(
        "Manifest-Version: 1.0\n\nName: x\nMulti-Release: true\n")
    # continuation line joining
    assert multi_release_enabled("Multi-Release: tr\n ue\n")


def test_manifest_parse_crlf():
    attrs = parse_manifest_main_section(
        "Manifest-Version: 1.0\r\nMulti-Release: true\r\n\r\nName: x\r\n")
    assert attrs["multi-release"] == "true"


def test_classify_classes():
    q = entries(("a/B.class", 1), ("META-INF/versions/11/a/B.class", 2))
    assert classify(q, "Multi-Release: true\n")["class"] == "resolved"
    assert classify(q, "Manifest-Version: 1.0\n")["class"] == \
        "truly_unresolved"
    assert classify(q, None)["class"] == "truly_unresolved"
    assert classify(entries(("a/B.class", 1)), None)["class"] == "no_overlay"


def test_family_signature_shade_invariant():
    a = [{"path": "shaded/x/fdp/BigSignificand.class"},
         {"path": "shaded/x/fdp/FastDoubleSwar.class"}]
    b = [{"path": "com/fasterxml/jackson/core/internal/shaded/fdp/v2/BigSignificand.class"},
         {"path": "com/fasterxml/jackson/core/internal/shaded/fdp/v2/FastDoubleSwar.class"}]
    assert family_signature(a) == family_signature(b)


def _make_jar(manifest, files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        if manifest is not None:
            z.writestr("META-INF/MANIFEST.MF", manifest)
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


def test_range_parser_matches_zipfile(tmp_path=None):
    data = _make_jar("Manifest-Version: 1.0\r\n\r\n",
                     {"a/B.class": b"\xca\xfe\xba\xbe" * 10,
                      "META-INF/versions/11/a/B.class": b"\xca\xfe\xba\xbf" * 10})
    cd_off, cd_size = find_eocd(data[-65557:], len(data))
    parsed = parse_central_directory(data[cd_off:cd_off + cd_size])
    zf = zipfile.ZipFile(io.BytesIO(data))
    assert set(parsed) == set(zf.namelist())
    for info in zf.infolist():
        assert parsed[info.filename][0] == info.CRC


def test_eocd_missing_fails_closed():
    try:
        find_eocd(b"not a zip at all", 16)
        raise AssertionError("should have raised")
    except JarParseError:
        pass


def test_classify_local(tmp_path=None):
    import tempfile, os
    data = _make_jar("Manifest-Version: 1.0\n\n",
                     {"a/B.class": b"one", "META-INF/versions/11/a/B.class": b"two"})
    with tempfile.NamedTemporaryFile(suffix=".jar", delete=False) as f:
        f.write(data)
        name = f.name
    try:
        assert classify_local(Path(name))["class"] == "truly_unresolved"
    finally:
        os.unlink(name)
```
