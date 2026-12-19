from zipfile import ZipFile
from paper_demo_agent.ui.files import _make_zip, _read_file_preview, _file_preview_choices


def test_export_and_preview_only_regular_project_files(tmp_path):
    root = tmp_path / "demo"
    root.mkdir()
    private = tmp_path / "outside.txt"
    private.write_text("not a demo")
    (root / "link.txt").symlink_to(private)
    (root / "index.html").write_text("<h1>demo</h1>")
    assert _file_preview_choices(str(root)) == ["index.html"]
    assert "not a demo" not in _read_file_preview(str(root), "../outside.txt")
    assert "not a demo" not in _read_file_preview(str(root), "link.txt")
    with ZipFile(_make_zip(str(root))) as archive:
        assert archive.namelist() == ["index.html"]
        assert archive.read("index.html") == b"<h1>demo</h1>"


def test_preview_is_bounded(tmp_path):
    (tmp_path / "sample.md").write_text(chr(96) * 3 + "\n" + "line\n" * 500)
    result = _read_file_preview(str(tmp_path), "sample.md")
    assert result.startswith(chr(96) * 4 + "markdown")
    assert "truncated" in result and len(result) < 2000
