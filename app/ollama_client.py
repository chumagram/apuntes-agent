from __future__ import annotations

import logging

import requests


FORMALIZATION_PROMPT = (
    "Formalizá el siguiente texto proveniente de una transcripción de audio. "
    "No elimines conceptos, no resumas, no agregues información nueva. "
    "Solo corregí redacción, puntuación, repeticiones evidentes y transformalo "
    "en un lenguaje profesional, claro y ordenado. Conservá todos los temas mencionados."
)


class OllamaClient:
    def __init__(self, base_url: str, model: str, logger: logging.Logger, timeout_seconds: int = 600) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.logger = logger
        self.timeout_seconds = timeout_seconds

    def formalize(self, transcription: str) -> str:
        self.logger.info("Formalizando transcripcion con Ollama (%s).", self.model)
        payload = {
            "model": self.model,
            "prompt": f"{FORMALIZATION_PROMPT}\n\nTexto:\n{transcription}",
            "stream": False,
        }
        response = requests.post(
            f"{self.base_url}/api/generate",
            json=payload,
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()

        data = response.json()
        formalized = data.get("response", "").strip()
        if not formalized:
            raise RuntimeError("Ollama respondio sin contenido")
        return formalized
