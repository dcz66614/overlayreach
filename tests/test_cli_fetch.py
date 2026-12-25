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
