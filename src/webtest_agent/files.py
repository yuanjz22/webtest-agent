"""File fixtures and bounded, read-only inspection of completed downloads."""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import re
import tarfile
import zlib
from pathlib import Path, PureWindowsPath


def resolve_upload_files(paths: tuple[Path, ...]) -> tuple[Path, ...]:
    files = tuple(dict.fromkeys(Path(path).resolve() for path in paths))
    if any(not path.is_file() for path in files):
        raise ValueError("Each --upload-file must identify an existing file")
    return files


def safe_download_name(suggested: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", PureWindowsPath(suggested).name).strip(". ")
    if not name or PureWindowsPath(name).is_reserved():
        return "download" + Path(name).suffix
    suffix = "".join(Path(name).suffixes[-2:])[:20]
    return name[:160 - len(suffix)] + suffix if len(name) > 160 else name


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _csv_facts(path: Path, prefix: str) -> list[str]:
    with path.open("rb") as source:
        data = source.read(65537)
    if len(data) > 65536:
        return [f"{prefix} CSV preview unavailable above 64 KiB"]
    text = data.decode("utf-8-sig")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = "excel"
    rows = list(csv.reader(io.StringIO(text, newline=""), dialect, strict=True))
    if not rows:
        return [f"{prefix} CSV contains no rows"]
    facts = []
    shown = 0
    for index, row in enumerate(rows[:25]):
        field = "header" if index == 0 else f"row {index}"
        value = json.dumps(row, ensure_ascii=False)
        if len(value) <= 500:
            facts.append(f"{prefix} CSV {field} {value}")
            shown += int(index > 0)
    facts.append(f"{prefix} CSV data rows {len(rows) - 1} with {shown} data rows shown")
    return facts


def _archive_fact(path: Path, prefix: str) -> str:
    # Read to EOF for small archives to validate gzip without extracting members.
    limit = 8 * 1024 * 1024
    with gzip.open(path, "rb") as source:
        data = source.read(limit + 1)
    if len(data) > limit:
        return f"{prefix} Gzip TAR contents exceed the 8 MiB inspection limit"
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        names = [member.name for member in archive if member.isfile()]
    if not names:
        return f"{prefix} Gzip TAR archive contains no files"
    return f"{prefix} Valid gzip TAR archive with {len(names)} files"


def describe_download(path: Path, file_id: str, artifact_dir: Path) -> dict:
    size = path.stat().st_size
    digest = file_sha256(path)
    prefix = f"[download:{file_id}]"
    facts = [f"{prefix} Completed {json.dumps(path.name, ensure_ascii=False)} with {size} bytes and SHA-256 {digest}"]
    try:
        if path.suffix.lower() == ".csv":
            facts.extend(_csv_facts(path, prefix))
        elif path.name.lower().endswith((".tgz", ".tar.gz")):
            facts.append(_archive_fact(path, prefix))
    except (csv.Error, tarfile.TarError, UnicodeError, EOFError, OSError, zlib.error):
        facts.append(f"{prefix} File format could not be parsed")
    return {"id": file_id, "name": path.name, "path": path.relative_to(artifact_dir).as_posix(),
            "size_bytes": size, "sha256": digest, "facts": facts}
