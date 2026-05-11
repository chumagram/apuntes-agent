from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from app.config import SUPPORTED_AUDIO_EXTENSIONS


@dataclass(frozen=True)
class AudioCandidate:
    path: Path
    sha256: str
    size_bytes: int
    modified_time: float


def is_supported_audio(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in SUPPORTED_AUDIO_EXTENSIONS


def calculate_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def _is_inside(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def scan_audio_files(input_dir: Path, excluded_dirs: list[Path] | None = None) -> list[AudioCandidate]:
    excluded_dirs = excluded_dirs or []
    candidates: list[AudioCandidate] = []

    for path in sorted(input_dir.rglob("*")):
        if any(_is_inside(path, excluded_dir) for excluded_dir in excluded_dirs):
            continue
        if not is_supported_audio(path):
            continue

        stat = path.stat()
        candidates.append(
            AudioCandidate(
                path=path,
                sha256=calculate_sha256(path),
                size_bytes=stat.st_size,
                modified_time=stat.st_mtime,
            )
        )

    return candidates
