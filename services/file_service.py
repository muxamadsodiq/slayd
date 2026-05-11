"""Extract plain text from uploaded user files (PDF / DOCX / TXT)."""
from __future__ import annotations

import asyncio
import io
import logging
from typing import Tuple

from docx import Document
from pypdf import PdfReader

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_TEXT_CHARS = 60_000  # cap fed to Groq to keep prompts under token limit


def _extract_pdf(blob: bytes) -> str:
    reader = PdfReader(io.BytesIO(blob))
    chunks: list[str] = []
    for page in reader.pages:
        try:
            chunks.append(page.extract_text() or "")
        except Exception as exc:  # noqa: BLE001
            logger.warning("PDF page parse failed: %s", exc)
    return "\n".join(c for c in chunks if c).strip()


def _extract_docx(blob: bytes) -> str:
    doc = Document(io.BytesIO(blob))
    paragraphs = [p.text for p in doc.paragraphs if p.text and p.text.strip()]
    # Also pull text from tables — common in Uzbek lecture notes.
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text and cell.text.strip():
                    paragraphs.append(cell.text)
    return "\n".join(paragraphs).strip()


def _extract_txt(blob: bytes) -> str:
    for enc in ("utf-8", "utf-16", "cp1251", "latin-1"):
        try:
            return blob.decode(enc).strip()
        except UnicodeDecodeError:
            continue
    return blob.decode("utf-8", errors="ignore").strip()


def _extract_sync(blob: bytes, extension: str) -> str:
    ext = extension.lower()
    if ext == ".pdf":
        text = _extract_pdf(blob)
    elif ext == ".docx":
        text = _extract_docx(blob)
    elif ext == ".txt":
        text = _extract_txt(blob)
    else:
        raise ValueError(f"Unsupported extension: {extension}")

    if len(text) > MAX_TEXT_CHARS:
        text = text[:MAX_TEXT_CHARS]
    return text


async def extract_text(blob: bytes, extension: str) -> str:
    return await asyncio.to_thread(_extract_sync, blob, extension)


def file_size_mb(num_bytes: int) -> float:
    return round(num_bytes / (1024 * 1024), 2)


def detect_extension(filename: str | None) -> Tuple[str, bool]:
    """Return (ext_lowercase, is_supported)."""
    if not filename:
        return "", False
    idx = filename.rfind(".")
    if idx == -1:
        return "", False
    ext = filename[idx:].lower()
    return ext, ext in SUPPORTED_EXTENSIONS
