"""Utility to load master resumes from .docx, .md, or .txt files."""
import io
import os
from docx import Document


DEFAULT_SAMPLE_RESUME = os.path.join(
    "data", "sample_resumes", "sample_resume.docx"
)


def extract_text_from_docx_bytes(file_bytes: bytes) -> str:
    """Extracts text (paragraphs and tables) from a .docx byte stream."""
    doc = Document(io.BytesIO(file_bytes))
    lines = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            lines.append(text)

    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                lines.append(row_text)

    return "\n".join(lines)


def load_resume_from_path(path: str = DEFAULT_SAMPLE_RESUME) -> str:
    """Loads resume text from a local .docx, .md, or .txt file."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Resume file not found: {path}")

    if path.lower().endswith(".docx"):
        with open(path, "rb") as f:
            return extract_text_from_docx_bytes(f.read())

    with open(path, "r", encoding="utf-8") as f:
        return f.read()
