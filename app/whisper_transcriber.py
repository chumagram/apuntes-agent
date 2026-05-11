from __future__ import annotations

import logging
from pathlib import Path

from faster_whisper import WhisperModel


def _cuda_device_count() -> int:
    try:
        import ctranslate2

        return int(ctranslate2.get_cuda_device_count())
    except Exception:
        return 0


class WhisperTranscriber:
    def __init__(self, model_name: str, logger: logging.Logger) -> None:
        self.model_name = model_name
        self.logger = logger
        self.device = "cuda" if _cuda_device_count() > 0 else "cpu"
        self.compute_type = "float16" if self.device == "cuda" else "int8"

        if self.device == "cuda":
            self.logger.info("CUDA detectado. Whisper se ejecutara en GPU.")
        else:
            self.logger.warning("CUDA no esta disponible. Whisper continuara en CPU.")

        self.model = self._load_model()

    def _load_model(self) -> WhisperModel:
        try:
            return WhisperModel(self.model_name, device=self.device, compute_type=self.compute_type)
        except Exception:
            if self.device == "cuda":
                self.logger.exception("No se pudo cargar Whisper en CUDA. Reintentando en CPU.")
                self.device = "cpu"
                self.compute_type = "int8"
                return WhisperModel(self.model_name, device=self.device, compute_type=self.compute_type)
            raise

    def transcribe(self, audio_path: Path) -> str:
        self.logger.info("Transcribiendo: %s", audio_path.name)
        segments, _info = self.model.transcribe(
            str(audio_path),
            vad_filter=True,
            beam_size=5,
        )
        text = "\n".join(segment.text.strip() for segment in segments if segment.text.strip())
        if not text.strip():
            raise RuntimeError("Whisper no genero texto para este audio")
        return text.strip()
