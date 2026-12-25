# Unit test report

```
PASS test_cli_fetch.py::test_404_is_no_main_jar
PASS test_cli_fetch.py::test_429_is_hard_stop
PASS test_cli_fetch.py::test_cli_exit_codes
PASS test_cli_fetch.py::test_cli_json_output
PASS test_cli_fetch.py::test_jar_url
PASS test_cli_fetch.py::test_screen_jar_cd_outside_tail_and_long_extra
PASS test_cli_fetch.py::test_screen_jar_http200_fallback_counts_full_body
PASS test_cli_fetch.py::test_screen_jar_lowercase_manifest
PASS test_cli_fetch.py::test_screen_jar_range_path
PASS test_core.py::test_central_directory_truncated_fails_closed
PASS test_core.py::test_classify_classes
PASS test_core.py::test_classify_local
PASS test_core.py::test_eocd_comment_signature_and_zip64_count
PASS test_core.py::test_eocd_missing_fails_closed
PASS test_core.py::test_family_signature_shade_invariant
PASS test_core.py::test_manifest_entry_case_insensitive
PASS test_core.py::test_manifest_name_with_space_before_colon_invalid
PASS test_core.py::test_manifest_parse_crlf
PASS test_core.py::test_manifest_rules
PASS test_core.py::test_module_info_never_qualifies
PASS test_core.py::test_qualified_requires_baseline_and_different_crc
PASS test_core.py::test_range_parser_matches_zipfile
PASS test_core.py::test_version_dir_format
23 passed, 0 failed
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


class _Resp:
    """Minimal urlopen response double honouring Range like Central."""

    def __init__(self, data, status=206, headers=None):
        self._data, self.status = data, status
        self.headers = headers or {}

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _jar_bytes(manifest_name="META-INF/MANIFEST.MF",
               manifest="Manifest-Version: 1.0\r\nMulti-Release: true\r\n\r\n",
               extra=b""):
    import io, zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        if manifest is not None:
            z.writestr(manifest_name, manifest)
        z.writestr("a/B.class", b"one" * 50)
        z.writestr("META-INF/versions/11/a/B.class", b"two" * 50)
        if extra:
            z.writestr("pad.bin", extra)
    return buf.getvalue()


def _range_server(data, ignore_range=False):
    def fake_urlopen(req, timeout=30):
        rng = req.headers.get("Range", "")
        if ignore_range or not rng:
            return _Resp(data, status=200)
        spec = rng.split("=", 1)[1]
        if spec.startswith("-"):
            n = int(spec[1:])
            body = data[-n:]
            return _Resp(body, headers={
                "Content-Range": f"bytes {len(data)-len(body)}-"
                                 f"{len(data)-1}/{len(data)}"})
        a, b = (int(x) for x in spec.split("-"))
        return _Resp(data[a:b + 1], headers={
            "Content-Range": f"bytes {a}-{b}/{len(data)}"})
    return fake_urlopen


def test_screen_jar_range_path():
    data = _jar_bytes()
    with mock.patch("urllib.request.urlopen", _range_server(data)):
        entries, manifest, fetched, size = fetch.screen_jar(
            "https://repo1.maven.org/x.jar")
    assert size == len(data) and "Multi-Release: true" in manifest
    assert "META-INF/versions/11/a/B.class" in entries
    assert fetched < size + 2000  # tail + manifest window only


def test_screen_jar_cd_outside_tail_and_long_extra():
    # Shrink the tail window (monkeypatched TAIL_BYTES) so the central
    # directory starts before it, forcing the separate CD range fetch;
    # a manifest local-header extra field >512B forces the manifest
    # refetch branch. (R2 review: a large pad entry does not do this --
    # it pushes cd_off and size up together.)
    import io, zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        info = zipfile.ZipInfo("META-INF/MANIFEST.MF")
        info.extra = b"\x55\x54\x05\x00" + b"x" * 900
        z.writestr(info, "Manifest-Version: 1.0\r\n\r\n")
        z.writestr("a/B.class", b"one")
        z.writestr("META-INF/versions/11/a/B.class", b"two")
    data = buf.getvalue()
    with mock.patch.object(fetch, "TAIL_BYTES", 64), \
            mock.patch("urllib.request.urlopen", _range_server(data)):
        entries, manifest, fetched, size = fetch.screen_jar(
            "https://repo1.maven.org/x.jar")
    assert manifest is not None and "Manifest-Version" in manifest
    assert len(entries) == 3


def test_screen_jar_lowercase_manifest():
    data = _jar_bytes(manifest_name="meta-inf/manifest.mf")
    with mock.patch("urllib.request.urlopen", _range_server(data)):
        entries, manifest, fetched, size = fetch.screen_jar(
            "https://repo1.maven.org/x.jar")
    assert manifest is not None and "Multi-Release: true" in manifest


def test_screen_jar_http200_fallback_counts_full_body():
    data = _jar_bytes()
    with mock.patch("urllib.request.urlopen",
                    _range_server(data, ignore_range=True)):
        entries, manifest, fetched, size = fetch.screen_jar(
            "https://repo1.maven.org/x.jar")
    assert "Multi-Release: true" in manifest
    # Server sent the whole body on every request; accounting must not
    # pretend only the slices were received.
    assert fetched >= len(data)


def test_429_is_hard_stop():
    import urllib.error
    err = urllib.error.HTTPError("u", 429, "slow down", {}, None)
    with mock.patch("urllib.request.urlopen", side_effect=err):
        try:
            fetch.screen_jar("https://repo1.maven.org/x.jar")
            raise AssertionError("should raise")
        except fetch.RateLimited:
            pass


def test_404_is_no_main_jar():
    import urllib.error
    err = urllib.error.HTTPError("u", 404, "nope", {}, None)
    with mock.patch("urllib.request.urlopen", side_effect=err):
        try:
            fetch.screen_jar("https://repo1.maven.org/x.jar")
            raise AssertionError("should raise")
        except fetch.NoMainJar:
            pass


def test_cli_json_output(capsys=None):
    import io, json, tempfile, os, zipfile, contextlib
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("meta-inf/manifest.mf",
                   "Manifest-Version: 1.0\nMulti-Release: true\n\n")
        z.writestr("a/B.class", b"one")
        z.writestr("META-INF/versions/11/a/B.class", b"two")
    f = tempfile.NamedTemporaryFile(suffix=".jar", delete=False)
    f.write(buf.getvalue()); f.close()
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            rc = cli.main(["--json", f.name])
        assert rc == 0
        payload = json.loads(out.getvalue())
        assert payload["class"] == "resolved"
        assert payload["multi_release_enabled"] is True
    finally:
        os.unlink(f.name)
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
                                find_eocd, find_eocd_record,
                                multi_release_enabled,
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


def _cd_bytes(data):
    cd_off, cd_size = find_eocd(data[-65557:], len(data))
    return data[cd_off:cd_off + cd_size]


def test_central_directory_truncated_fails_closed():
    data = _make_jar("Manifest-Version: 1.0\n\n",
                     {"a/B.class": b"one",
                      "META-INF/versions/11/a/B.class": b"two"})
    cd = _cd_bytes(data)
    second = cd.find(b"PK\x01\x02", 4)
    corrupt_sig = cd[:second] + b"PX\x01\x02" + cd[second + 4:]
    for bad in (cd[:-5], cd + b"junk", corrupt_sig):
        try:
            parse_central_directory(bad)
            raise AssertionError("should have raised")
        except JarParseError:
            pass
    # EOCD entry-count mismatch is a parse error, not a short list.
    try:
        parse_central_directory(cd, expected_count=99)
        raise AssertionError("should have raised")
    except JarParseError:
        pass
    assert len(parse_central_directory(cd, expected_count=3)) == 3


def test_eocd_comment_signature_and_zip64_count():
    import struct as _s
    data = _make_jar("Manifest-Version: 1.0\n\n", {"a/B.class": b"one"})
    # Append a ZIP comment containing a fake EOCD signature; the real
    # record must still be found by exact comment-length validation.
    comment = b"note PK\x05\x06 fake record inside comment"
    eocd_at = data.rfind(b"PK\x05\x06")
    patched = bytearray(data)
    patched[eocd_at + 20:eocd_at + 22] = _s.pack("<H", len(comment))
    jar = bytes(patched) + comment
    cd_off, cd_size, n = find_eocd_record(jar[-65557:], len(jar))
    assert n == 2 and cd_off + cd_size == eocd_at
    # ZIP64 entry-count sentinel (0xFFFF) fails closed.
    patched2 = bytearray(data)
    patched2[eocd_at + 8:eocd_at + 10] = _s.pack("<H", 0xFFFF)
    patched2[eocd_at + 10:eocd_at + 12] = _s.pack("<H", 0xFFFF)
    try:
        find_eocd_record(bytes(patched2)[-65557:], len(patched2))
        raise AssertionError("should have raised")
    except JarParseError:
        pass


def test_manifest_name_with_space_before_colon_invalid():
    assert not multi_release_enabled("Multi-Release : true\n")
    assert multi_release_enabled("Multi-Release: true\n")


def test_manifest_entry_case_insensitive():
    from overlay_reach.core import find_manifest_entry
    assert find_manifest_entry({"meta-inf/manifest.mf": (0, 0, 0, 0, 0)}) \
        == "meta-inf/manifest.mf"
    assert find_manifest_entry({"META-INF/MANIFEST.MF": (0, 0, 0, 0, 0),
                                "meta-inf/manifest.mf": (0, 0, 0, 0, 0)}) \
        == "META-INF/MANIFEST.MF"
    assert find_manifest_entry({"a/B.class": (0, 0, 0, 0, 0)}) is None
```
