from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from docx import Document


@dataclass(frozen=True)
class OutputFiles:
    transcription_txt: Path
    note_md: Path
    note_docx: Path

    def as_dict(self) -> dict[str, Path]:
        return {
            "transcription_txt": self.transcription_txt,
            "note_md": self.note_md,
            "note_docx": self.note_docx,
        }


def safe_filename_stem(name: str) -> str:
    normalized = unicodedata.normalize("NFKD", name)
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", ascii_name).strip("._-")
    return cleaned or "audio"


def build_note_markdown(
    *,
    original_name: str,
    processed_at: datetime,
    mode: str,
    content: str,
) -> str:
    processed_at_text = processed_at.strftime("%Y-%m-%d %H:%M:%S")
    title = f"Apunte generado - {original_name} - {processed_at_text}"

    return (
        f"# {title}\n\n"
        "## 1. Datos del archivo\n\n"
        f"- Archivo original: {original_name}\n"
        f"- Fecha de procesamiento: {processed_at_text}\n"
        f"- Modo: {mode}\n\n"
        "## 2. Contenido\n\n"
        f"{content.strip()}\n\n"
        "----------------------------------------\n"
    )


def _output_paths_for_base(output_dir: Path, base_name: str) -> OutputFiles:
    return OutputFiles(
        transcription_txt=output_dir / f"{base_name}_transcripcion.txt",
        note_md=output_dir / f"{base_name}_apunte.md",
        note_docx=output_dir / f"{base_name}_apunte.docx",
    )


def _unique_output_paths(output_dir: Path, base_name: str) -> OutputFiles:
    for index in range(1000):
        candidate_base = base_name if index == 0 else f"{base_name}_{index}"
        paths = _output_paths_for_base(output_dir, candidate_base)
        if not any(path.exists() for path in paths.as_dict().values()):
            return paths

    raise RuntimeError(f"No se pudieron generar nombres de salida unicos para {base_name}")


class DocumentWriter:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir

    def write(
        self,
        *,
        original_audio_path: Path,
        transcription: str,
        final_content: str,
        processed_at: datetime,
        mode: str,
    ) -> OutputFiles:
        self.output_dir.mkdir(parents=True, exist_ok=True)

        date_prefix = processed_at.strftime("%Y%m%d_%H%M%S")
        safe_stem = safe_filename_stem(original_audio_path.stem)
        base_name = f"{date_prefix}_{safe_stem}"

        output_paths = _unique_output_paths(self.output_dir, base_name)

        note_markdown = build_note_markdown(
            original_name=original_audio_path.name,
            processed_at=processed_at,
            mode=mode,
            content=final_content,
        )

        output_paths.transcription_txt.write_text(transcription.strip() + "\n", encoding="utf-8")
        output_paths.note_md.write_text(note_markdown, encoding="utf-8")
        self._write_docx(
            path=output_paths.note_docx,
            original_name=original_audio_path.name,
            processed_at=processed_at,
            mode=mode,
            content=final_content,
        )

        return output_paths

    def _write_docx(
        self,
        *,
        path: Path,
        original_name: str,
        processed_at: datetime,
        mode: str,
        content: str,
    ) -> None:
        processed_at_text = processed_at.strftime("%Y-%m-%d %H:%M:%S")
        title = f"Apunte generado - {original_name} - {processed_at_text}"

        document = Document()
        document.add_heading(title, level=0)

        document.add_heading("1. Datos del archivo", level=1)
        document.add_paragraph(f"Archivo original: {original_name}", style="List Bullet")
        document.add_paragraph(f"Fecha de procesamiento: {processed_at_text}", style="List Bullet")
        document.add_paragraph(f"Modo: {mode}", style="List Bullet")

        document.add_heading("2. Contenido", level=1)
        for paragraph in content.strip().splitlines():
            document.add_paragraph(paragraph.strip() if paragraph.strip() else "")

        document.add_paragraph("----------------------------------------")
        document.save(path)
