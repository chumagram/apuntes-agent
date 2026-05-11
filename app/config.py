from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


SUPPORTED_AUDIO_EXTENSIONS = {".mp3", ".m4a", ".wav", ".mp4", ".aac", ".ogg", ".flac"}


@dataclass(frozen=True)
class Settings:
    audio_input_dir: Path
    processed_audio_dir: Path
    output_dir: Path
    error_dir: Path
    processed_state_path: Path
    whisper_model: str
    ollama_model: str
    ollama_base_url: str = "http://localhost:11434"

    def ensure_directories(self) -> None:
        self.audio_input_dir.mkdir(parents=True, exist_ok=True)
        self.processed_audio_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.error_dir.mkdir(parents=True, exist_ok=True)
        self.processed_state_path.parent.mkdir(parents=True, exist_ok=True)


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        raise RuntimeError(f"Falta configurar la variable de entorno {name} en .env")
    return value.strip()


def load_settings(
    env_path: str | Path = ".env",
    *,
    require_whisper: bool = True,
    require_ollama: bool = False,
) -> Settings:
    try:
        from dotenv import load_dotenv
    except ImportError as exc:
        raise RuntimeError("Falta instalar dependencias. Ejecuta: pip install -r requirements.txt") from exc

    load_dotenv(env_path)

    whisper_model = _required_env("WHISPER_MODEL") if require_whisper else os.getenv("WHISPER_MODEL", "medium").strip()
    ollama_model = _required_env("OLLAMA_MODEL") if require_ollama else os.getenv("OLLAMA_MODEL", "").strip()

    return Settings(
        audio_input_dir=Path(_required_env("AUDIO_INPUT_DIR")).expanduser().resolve(),
        processed_audio_dir=Path(_required_env("PROCESSED_AUDIO_DIR")).expanduser().resolve(),
        output_dir=Path(_required_env("OUTPUT_DIR")).expanduser().resolve(),
        error_dir=Path(_required_env("ERROR_DIR")).expanduser().resolve(),
        processed_state_path=Path(_required_env("PROCESSED_STATE_PATH")).expanduser().resolve(),
        whisper_model=whisper_model,
        ollama_model=ollama_model,
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip()
        or "http://localhost:11434",
    )
