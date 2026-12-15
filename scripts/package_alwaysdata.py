"""Package the current workspace for Alwaysdata using an explicit file allowlist."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
ENTRY_FILES = (
    "wsgi.py", "requirements.txt", "backend/config.py", "backend/run.py", "backend/requirements.txt",
    "backend/requirements-production.txt", "backend/requirements-ai.txt",
)
CONTENT = {
    "backend/app": {".py"},
    "backend/database": {".sql"},
    "frontend/templates": {".html"},
    "frontend/static": {".css", ".js", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".ico", ".woff2", ".md"},
}


def included_files():
    yield from (ROOT / name for name in ENTRY_FILES)
    for directory, suffixes in CONTENT.items():
        for path in sorted((ROOT / directory).rglob("*")):
            relative = path.relative_to(ROOT / directory)
            if any(part.startswith(".") for part in relative.parts):
                continue
            if path.is_file() and (path.suffix.lower() in suffixes or path.name == "LICENSE"):
                yield path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="path to a new deployment zip")
    target = parser.parse_args().archive.resolve()
    sources = list(included_files())
    for source in sources:
        if not source.is_file() or source.resolve() != source:
            parser.error(f"Missing or linked source file: {source.relative_to(ROOT)}")

    with ZipFile(target, "x", compression=ZIP_DEFLATED) as archive:
        for source in sources:
            archive.write(source, source.relative_to(ROOT).as_posix())
    with ZipFile(target) as archive:
        damaged = archive.testzip()
        if damaged:
            raise SystemExit(f"Invalid archive entry: {damaged}")
    with target.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    print(f"{target}: {len(sources)} files, {target.stat().st_size:,} bytes, SHA-256 {digest}")


if __name__ == "__main__":
    main()
