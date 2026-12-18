"""Document parsers for PDF, Markdown, and plain text.

Returns a list of (page_number, text, section_header) tuples so chunking can
preserve page-level and section-level metadata.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$", re.MULTILINE)


@dataclass
class ParsedPage:
    page_number: int
    text: str
    section_header: str | None = None


def parse_pdf(data: bytes, filename: str) -> List[ParsedPage]:
    """Parse a PDF byte buffer page by page using pypdf."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover
        raise ImportError("pypdf is required to parse PDF files") from exc

    import io

    reader = PdfReader(io.BytesIO(data))
    pages: List[ParsedPage] = []
    for i, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        pages.append(ParsedPage(page_number=i, text=text))
    return pages


def parse_markdown(data: bytes, filename: str) -> List[ParsedPage]:
    """Parse Markdown, splitting into blocks and tracking the current section header."""
    text = data.decode("utf-8", errors="replace")
    lines = text.split("\n")
    pages: List[ParsedPage] = []
    current_section: str | None = None
    buffer: List[str] = []
    page_number = 1

    def flush() -> None:
        nonlocal buffer
        if buffer:
            block = "\n".join(buffer).strip()
            if block:
                pages.append(
                    ParsedPage(page_number=page_number, text=block, section_header=current_section)
                )
            buffer = []

    for line in lines:
        m = _HEADING_RE.match(line)
        if m:
            flush()
            current_section = m.group(2).strip()
            buffer = [line]
        else:
            buffer.append(line)
            # Hard page break every ~50 lines so very long docs still page.
            if len(buffer) >= 50:
                flush()
                page_number += 1
    flush()
    if not pages:
        pages.append(ParsedPage(page_number=1, text=text.strip(), section_header=current_section))
    return pages


def parse_txt(data: bytes, filename: str) -> List[ParsedPage]:
    """Parse plain text, splitting on form feeds / double newlines into pages."""
    text = data.decode("utf-8", errors="replace")
    # Treat form feeds as explicit page breaks.
    raw_pages = text.split("\f")
    pages: List[ParsedPage] = []
    page_number = 1
    for raw in raw_pages:
        # Further split very long text into chunks of paragraphs.
        paragraphs = [p for p in raw.split("\n\n") if p.strip()]
        if not paragraphs:
            pages.append(ParsedPage(page_number=page_number, text=raw.strip()))
            page_number += 1
            continue
        for p in paragraphs:
            pages.append(ParsedPage(page_number=page_number, text=p.strip()))
            page_number += 1
    if not pages:
        pages.append(ParsedPage(page_number=1, text=text.strip()))
    return pages


def parse(data: bytes, content_type: str, filename: str) -> List[ParsedPage]:
    ct = (content_type or "").lower()
    name = (filename or "").lower()
    if "pdf" in ct or name.endswith(".pdf"):
        return parse_pdf(data, filename)
    if "markdown" in ct or "mdown" in ct or name.endswith((".md", ".markdown")):
        return parse_markdown(data, filename)
    # Default to plain text.
    return parse_txt(data, filename)
