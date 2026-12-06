"""Document generator utility: exports markdown resume to .md and formatted .docx."""
import os
from typing import Tuple
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


def save_resume_files(markdown_content: str, filename_prefix: str, output_dir: str = "data/output") -> Tuple[str, str]:
    """Saves tailored resume as both Markdown and styled DOCX file."""
    os.makedirs(output_dir, exist_ok=True)

    md_file = os.path.join(output_dir, f"{filename_prefix}.md")
    docx_file = os.path.join(output_dir, f"{filename_prefix}.docx")

    # 1. Write Markdown file
    with open(md_file, "w", encoding="utf-8") as f:
        f.write(markdown_content)

    # 2. Write Word Document (.docx)
    doc = Document()

    # Page Margins (0.75 in)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    lines = markdown_content.split("\n")
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Header 1 (Candidate Name)
        if stripped.startswith("# "):
            p = doc.add_paragraph()
            run = p.add_run(stripped.replace("# ", ""))
            run.font.size = Pt(20)
            run.font.bold = True
            run.font.color.rgb = RGBColor(30, 41, 59)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Header 2 (Section titles)
        elif stripped.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(3)
            run = p.add_run(stripped.replace("## ", "").upper())
            run.font.size = Pt(12)
            run.font.bold = True
            run.font.color.rgb = RGBColor(14, 116, 144)

        # Header 3 (Job / Role titles)
        elif stripped.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            run = p.add_run(stripped.replace("### ", ""))
            run.font.size = Pt(10.5)
            run.font.bold = True

        # Bullet point
        elif stripped.startswith("- "):
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run(stripped[2:])
            run.font.size = Pt(10)

        # Horizontal rule divider
        elif stripped == "---":
            continue

        # Normal text / summary
        else:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(3)
            run = p.add_run(stripped)
            run.font.size = Pt(10)

    doc.save(docx_file)
    return md_file, docx_file
