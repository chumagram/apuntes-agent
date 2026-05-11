from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class StateManager:
    def __init__(self, state_path: Path) -> None:
        self.state_path = state_path
        self.data: dict[str, Any] = {"version": 1, "files": {}}

    def load(self) -> None:
        if not self.state_path.exists():
            return

        with self.state_path.open("r", encoding="utf-8") as file:
            loaded = json.load(file)

        if not isinstance(loaded, dict):
            raise RuntimeError(f"El archivo de estado no tiene formato valido: {self.state_path}")

        loaded.setdefault("version", 1)
        loaded.setdefault("files", {})
        self.data = loaded

    def save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.state_path.with_suffix(self.state_path.suffix + ".tmp")
        with tmp_path.open("w", encoding="utf-8") as file:
            json.dump(self.data, file, ensure_ascii=False, indent=2)
        tmp_path.replace(self.state_path)

    def is_processed(self, file_id: str) -> bool:
        record = self.data["files"].get(file_id)
        return bool(record and record.get("status") == "processed")

    def mark_processed(
        self,
        *,
        file_id: str,
        original_path: Path,
        moved_path: Path,
        size_bytes: int,
        modified_time: float,
        mode: str,
        outputs: dict[str, Path],
    ) -> None:
        self.data["files"][file_id] = {
            "status": "processed",
            "original_path": str(original_path),
            "moved_path": str(moved_path),
            "original_name": original_path.name,
            "size_bytes": size_bytes,
            "modified_time": modified_time,
            "mode": mode,
            "outputs": {key: str(value) for key, value in outputs.items()},
            "processed_at": datetime.now().isoformat(timespec="seconds"),
        }

    def mark_error(
        self,
        *,
        file_id: str,
        original_path: Path,
        moved_path: Path | None,
        size_bytes: int,
        modified_time: float,
        error: str,
    ) -> None:
        self.data["files"][file_id] = {
            "status": "error",
            "original_path": str(original_path),
            "moved_path": str(moved_path) if moved_path else None,
            "original_name": original_path.name,
            "size_bytes": size_bytes,
            "modified_time": modified_time,
            "error": error,
            "failed_at": datetime.now().isoformat(timespec="seconds"),
        }
