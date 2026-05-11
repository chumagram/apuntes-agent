from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path


def _unique_destination(directory: Path, filename: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / filename
    if not destination.exists():
        return destination

    stem = destination.stem
    suffix = destination.suffix
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for index in range(1, 1000):
        candidate = directory / f"{stem}_{timestamp}_{index}{suffix}"
        if not candidate.exists():
            return candidate

    raise RuntimeError(f"No se pudo generar un nombre unico para {filename}")


def move_audio(audio_path: Path, destination_dir: Path) -> Path:
    destination = _unique_destination(destination_dir, audio_path.name)
    return Path(shutil.move(str(audio_path), str(destination)))
