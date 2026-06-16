"""
Shared utility functions.
"""

import io
import logging

log = logging.getLogger("localtalk")


def flatten_content(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(c.get("text", "") for c in content if isinstance(c, dict))
    return str(content or "")


def format_content(text: str) -> list:
    return [{"text": text, "type": "text"}]


def extract_file_text(data: bytes, ext: str) -> str | None:
    """Extract text content from uploaded files."""
    try:
        if ext in (".txt", ".md", ".csv", ".json", ".yaml", ".yml", ".xml"):
            return data.decode("utf-8")

        if ext == ".pdf":
            try:
                import fitz  # PyMuPDF

                doc = fitz.open(stream=data, filetype="pdf")
                text = "\n".join(page.get_text() for page in doc)
                doc.close()
                return text
            except ImportError:
                log.warning("PyMuPDF not installed, trying pypdf fallback")
                try:
                    from pypdf import PdfReader

                    reader = PdfReader(io.BytesIO(data))
                    return "\n".join(page.extract_text() for page in reader.pages)
                except ImportError:
                    return "[PDF text extraction requires PyMuPDF or pypdf]"

        return None
    except Exception as e:
        log.warning("error extracting text from %s file: %s", ext, e)
        return None
