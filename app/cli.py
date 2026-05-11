from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from app.audio_mover import move_audio
from app.config import Settings, load_settings
from app.file_scanner import AudioCandidate, scan_audio_files
from app.logger import configure_logging
from app.state_manager import StateManager

if TYPE_CHECKING:
    from app.document_writer import DocumentWriter
    from app.ollama_client import OllamaClient
    from app.whisper_transcriber import WhisperTranscriber


@dataclass
class RunSummary:
    found: int = 0
    skipped: int = 0
    planned: int = 0
    processed: int = 0
    failed: int = 0


def parse_bool(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise argparse.ArgumentTypeError("--ollama acepta solo true o false")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Genera apuntes de reuniones desde audios locales sincronizados con Google Drive Desktop."
    )
    parser.add_argument("--ollama", type=parse_bool, default=False, help="true para formalizar con Ollama. Default: false.")
    parser.add_argument("--dry-run", action="store_true", help="Muestra que audios procesaria sin transcribir.")
    parser.add_argument("--force", action="store_true", help="Reprocesa archivos aunque ya figuren como procesados.")
    return parser


def _pending_candidates(
    *,
    candidates: list[AudioCandidate],
    state: StateManager,
    force: bool,
    logger: logging.Logger,
    summary: RunSummary,
) -> list[AudioCandidate]:
    pending: list[AudioCandidate] = []

    for candidate in candidates:
        if state.is_processed(candidate.sha256) and not force:
            summary.skipped += 1
            logger.info("Omitido porque ya fue procesado: %s", candidate.path.name)
            continue
        pending.append(candidate)

    summary.planned = len(pending)
    return pending


def _process_candidate(
    *,
    candidate: AudioCandidate,
    settings: Settings,
    state: StateManager,
    transcriber: WhisperTranscriber,
    writer: DocumentWriter,
    ollama_client: OllamaClient | None,
    logger: logging.Logger,
) -> None:
    mode = "formalizado con Ollama" if ollama_client else "transcripcion literal"
    moved_error_path = None

    try:
        transcription = transcriber.transcribe(candidate.path)
        final_content = ollama_client.formalize(transcription) if ollama_client else transcription

        processed_at = datetime.now()
        outputs = writer.write(
            original_audio_path=candidate.path,
            transcription=transcription,
            final_content=final_content,
            processed_at=processed_at,
            mode=mode,
        )

        moved_path = move_audio(candidate.path, settings.processed_audio_dir)
        state.mark_processed(
            file_id=candidate.sha256,
            original_path=candidate.path,
            moved_path=moved_path,
            size_bytes=candidate.size_bytes,
            modified_time=candidate.modified_time,
            mode=mode,
            outputs=outputs.as_dict(),
        )
        state.save()
        logger.info("Procesado correctamente: %s", candidate.path.name)
    except Exception as exc:
        logger.exception("Error procesando %s: %s", candidate.path.name, exc)
        try:
            if candidate.path.exists():
                moved_error_path = move_audio(candidate.path, settings.error_dir)
                logger.info("Audio movido a carpeta de errores: %s", moved_error_path)
        except Exception as move_exc:
            logger.exception("No se pudo mover el audio con error: %s", move_exc)

        state.mark_error(
            file_id=candidate.sha256,
            original_path=candidate.path,
            moved_path=moved_error_path,
            size_bytes=candidate.size_bytes,
            modified_time=candidate.modified_time,
            error=str(exc),
        )
        state.save()
        raise


def _log_summary(summary: RunSummary, dry_run: bool, logger: logging.Logger) -> None:
    logger.info("Resumen de ejecucion")
    logger.info("Audios encontrados: %s", summary.found)
    logger.info("Audios omitidos por estado: %s", summary.skipped)
    logger.info("Audios pendientes: %s", summary.planned)

    if dry_run:
        logger.info("Dry-run activo: no se transcribio ni se movio ningun audio.")
        return

    logger.info("Audios procesados: %s", summary.processed)
    logger.info("Audios con error: %s", summary.failed)


def run(args: argparse.Namespace, logger: logging.Logger) -> int:
    settings = load_settings(
        require_whisper=not args.dry_run,
        require_ollama=args.ollama and not args.dry_run,
    )
    settings.ensure_directories()

    state = StateManager(settings.processed_state_path)
    state.load()

    logger.info("Escaneando audios en: %s", settings.audio_input_dir)
    candidates = scan_audio_files(
        settings.audio_input_dir,
        excluded_dirs=[settings.processed_audio_dir, settings.error_dir, settings.output_dir],
    )

    summary = RunSummary(found=len(candidates))
    pending = _pending_candidates(
        candidates=candidates,
        state=state,
        force=args.force,
        logger=logger,
        summary=summary,
    )

    if args.dry_run:
        for candidate in pending:
            logger.info("Dry-run: procesaria %s", candidate.path)
        _log_summary(summary, dry_run=True, logger=logger)
        return 0

    if not pending:
        _log_summary(summary, dry_run=False, logger=logger)
        return 0

    from app.document_writer import DocumentWriter
    from app.ollama_client import OllamaClient
    from app.whisper_transcriber import WhisperTranscriber

    transcriber = WhisperTranscriber(settings.whisper_model, logger)
    writer = DocumentWriter(settings.output_dir)
    ollama_client = OllamaClient(settings.ollama_base_url, settings.ollama_model, logger) if args.ollama else None

    for candidate in pending:
        try:
            _process_candidate(
                candidate=candidate,
                settings=settings,
                state=state,
                transcriber=transcriber,
                writer=writer,
                ollama_client=ollama_client,
                logger=logger,
            )
            summary.processed += 1
        except Exception:
            summary.failed += 1

    _log_summary(summary, dry_run=False, logger=logger)
    return 1 if summary.failed else 0


def main(argv: list[str] | None = None) -> int:
    logger = configure_logging()
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return run(args, logger)
    except Exception as exc:
        logger.exception("Ejecucion interrumpida: %s", exc)
        return 1
