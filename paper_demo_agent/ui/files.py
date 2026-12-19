"""Bounded text previews and exports for a single generated demo."""

from pathlib import Path
import re
import tempfile
import zipfile
from typing import Optional

LANG = {
    "py": "python",
    "js": "javascript",
    "html": "html",
    "css": "css",
    "md": "markdown",
    "json": "json",
    "txt": "text",
    "tex": "latex",
    "sh": "bash",
    "svg": "xml",
}
PREVIEW_LIMIT = 96 * 1024


def _files(root: Path):
    for path in root.rglob("*"):
        if (
            path.is_file()
            and not path.is_symlink()
            and path.resolve().is_relative_to(root)
        ):
            yield path


def _file_preview_choices(output_dir: str) -> list[str]:
    if not output_dir:
        return []
    root = Path(output_dir).resolve()
    return sorted(
        str(f.relative_to(root)) for f in _files(root) if f.suffix.lower()[1:] in LANG
    )[:30]


def _read_file_preview(output_dir: str, filename: str) -> str:
    if not output_dir or not filename:
        return ""
    try:
        root = Path(output_dir).resolve()
        path = root / filename
        if (
            path.is_symlink()
            or not path.resolve().is_relative_to(root)
            or not path.is_file()
        ):
            return "File unavailable."
        lang = LANG.get(path.suffix.lower()[1:])
        if not lang:
            return "Download the ZIP to view this file."
        with path.open("rb") as source:
            data = source.read(PREVIEW_LIMIT + 1)
        lines = data[:PREVIEW_LIMIT].decode("utf-8", "replace").splitlines()
        shown = "\n".join(lines[:300])
        if len(data) > PREVIEW_LIMIT or len(lines) > 300:
            shown += "\n\n… Preview truncated. Download the ZIP for the full file."
        width = max((len(run) for run in re.findall(r"\x60+", shown)), default=0)
        fence = "`" * max(3, width + 1)
        return f"{fence}{lang}\n{shown}\n{fence}"
    except (ValueError, OSError, RuntimeError):
        return "File unavailable."


def _make_zip(output_dir: str) -> Optional[str]:
    if not output_dir:
        return None
    root = Path(output_dir).resolve()
    if not root.is_dir():
        return None
    with tempfile.NamedTemporaryFile(
        dir=root.parent, prefix=root.name + "-", suffix=".zip", delete=False
    ) as f:
        target = Path(f.name)
    try:
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in _files(root):
                archive.write(path, path.relative_to(root))
        final = root.parent / (root.name + ".zip")
        target.replace(final)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    return str(final)
