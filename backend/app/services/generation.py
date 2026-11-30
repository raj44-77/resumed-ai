"""
PDF and DOCX document generation.
The generation service is template-agnostic: it takes a TemplateOutput
(produced by app.templates.registry.render) and produces a downloadable
document.
ReportLab's 'platypus' is used for PDF generation. The output is pure
text - no images, no tables, no columns - so ATS parsers can extract
every word. That is the point of 'ATS-friendly.'
python-docx is used for DOCX generation. Same principle: simple paragraph
styles, no fancy formatting.
"""
from __future__ import annotations
import io
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)
from app.templates.registry import TemplateOutput
# ---------------------------------------------------------------------------
# PDF generation
# ---------------------------------------------------------------------------
def _pdf_styles():
    """Build the paragraph styles for the PDF."""
    base = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "NameStyle",
        parent=base["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        spaceAfter=2,
        alignment=TA_LEFT,
    )
    contact_style = ParagraphStyle(
        "ContactStyle",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor="#333333",
        spaceAfter=10,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        spaceBefore=10,
        spaceAfter=4,
        textColor="#111111",
    )
    body_style = ParagraphStyle(
        "BodyStyle",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=13,
        spaceAfter=0,
    )
    return name_style, contact_style, heading_style, body_style
def _escape(s: str) -> str:
    """Escape text for ReportLab's mini-HTML."""
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
def _contact_line_from_output(output: TemplateOutput) -> str:
    """
    Pull the contact line out of the HTML preview (first div after h1).
    The templates already build a contact line; we extract it so the PDF
    matches the preview. If extraction fails, return an empty string.
    """
    html = output.html_preview
    marker_start = 'margin-top:4px;">'
    marker_end = "</div>"
    i = html.find(marker_start)
    if i < 0:
        return ""
    j = html.find(marker_end, i + len(marker_start))
    if j < 0:
        return ""
    raw = html[i + len(marker_start) : j]
    # Unescape the basic entities we may have escaped in _wrap_html
    return raw.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
def generate_pdf(output: TemplateOutput, dest: Path) -> Path:
    """
    Render a TemplateOutput to a PDF at dest. Returns the destination path.
    """
    name_style, contact_style, heading_style, body_style = _pdf_styles()
    # Extract name from template output's first section? No - from html preview <h1>.
    # The templates put the candidate name in <h1> and contact in the next div.
    html = output.html_preview
    h1_start = html.find("<h1")
    h1_close = html.find(">", h1_start)
    h1_end = html.find("</h1>", h1_close)
    if h1_start >= 0 and h1_close >= 0 and h1_end >= 0:
        name = html[h1_close + 1 : h1_end]
    else:
        name = ""
    contact = _contact_line_from_output(output)
    doc = SimpleDocTemplate(
        str(dest),
        pagesize=LETTER,
        leftMargin=1 * inch,
        rightMargin=1 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=f"Resume - {name}",
        author=name,
    )
    flowables = []
    if name:
        flowables.append(Paragraph(_escape(name), name_style))
    if contact:
        flowables.append(Paragraph(_escape(contact), contact_style))
    flowables.append(Spacer(1, 6))
    for section in output.sections:
        flowables.append(Paragraph(_escape(section.heading), heading_style))
        # Preserve line breaks inside the body.
        for line in section.body.split("\n"):
            if line.strip():
                flowables.append(
                    Paragraph(_escape(line), body_style)
                )
            else:
                flowables.append(Spacer(1, 4))
    doc.build(flowables)
    return dest
# ---------------------------------------------------------------------------
# DOCX generation
# ---------------------------------------------------------------------------
def generate_docx(output: TemplateOutput, dest: Path) -> Path:
    """
    Render a TemplateOutput to a DOCX at dest. Returns the destination path.
    """
    # Extract name from HTML preview.
    html = output.html_preview
    h1_start = html.find("<h1")
    h1_close = html.find(">", h1_start)
    h1_end = html.find("</h1>", h1_close)
    if h1_start >= 0 and h1_close >= 0 and h1_end >= 0:
        name = html[h1_close + 1 : h1_end]
    else:
        name = ""
    contact = _contact_line_from_output(output)
    doc = Document()
    # Margins
    for section in doc.sections:
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
    if name:
        h = doc.add_heading(name, level=1)
        for run in h.runs:
            run.font.size = Pt(18)
    if contact:
        p = doc.add_paragraph(contact)
        for run in p.runs:
            run.font.size = Pt(9)
    for section in output.sections:
        doc.add_heading(section.heading, level=2)
        for line in section.body.split("\n"):
            if line.strip():
                doc.add_paragraph(line)
            else:
                doc.add_paragraph("")
    doc.save(str(dest))
    return dest
# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------
def generate(
    output: TemplateOutput,
    fmt: str,
    dest_dir: Path,
    file_stem: str,
) -> Path:
    """
    Generate a document in the requested format.
    Args:
        output: the TemplateOutput from a template render
        fmt:    'pdf' or 'docx'
        dest_dir: directory to write into (created if missing)
        file_stem: filename without extension
    Returns the path to the generated file.
    """
    dest_dir = dest_dir.resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)
    if fmt == "pdf":
        dest = dest_dir / f"{file_stem}.pdf"
        return generate_pdf(output, dest)
    if fmt == "docx":
        dest = dest_dir / f"{file_stem}.docx"
        return generate_docx(output, dest)
    raise ValueError(f"Unsupported format: {fmt!r} (expected 'pdf' or 'docx')")