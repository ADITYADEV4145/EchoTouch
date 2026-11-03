import hashlib
import json
import zipfile

from phase3.evidence import freeze_sources


def test_source_archive_contains_exact_bytes_without_data_or_recordings(tmp_path):
    root = tmp_path / "root"
    output = tmp_path / "output"
    (root / "src").mkdir(parents=True)
    output.mkdir()
    (root / "src/a.py").write_text("answer = 42\n")
    (root / "pyproject.toml").write_text("test")
    (root / "uv.lock").write_text("locked")
    (root / "secret-recording.png").write_bytes(b"not included")
    digest = freeze_sources(root, output)
    assert len(digest) == 64
    with zipfile.ZipFile(output / "source_snapshot.zip") as archive:
        manifest = json.loads(archive.read("SOURCE_MANIFEST.json"))
        assert "secret-recording.png" not in archive.namelist()
        assert all(hashlib.sha256(archive.read(p)).hexdigest() == h for p, h in manifest.items())
