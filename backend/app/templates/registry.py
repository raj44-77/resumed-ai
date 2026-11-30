"""
Resume template registry.
A template is a function that takes an OptimizedResume and returns a
TemplateOutput: an ordered list of sections plus an HTML preview string.
Three templates are registered in v1:
    - classic_ats:  conservative, single-column, all sections visible
    - modern_ats:   single-column with a highlighted skills band
    - minimal_ats:  compact, no decorative elements, maximum keyword density
Each template's HTML preview uses inline styles so the frontend can
inject it directly without a stylesheet.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable
from app.schemas.optimize import OptimizedResume
# ---------------------------------------------------------------------------
# Output models
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class TemplateSection:
    """One heading + body block in the rendered resume."""
    heading: str
    body: str
@dataclass(frozen=True)
class TemplateOutput:
    """The structured output of a template render."""
    template_id: str
    template_name: str
    sections: list[TemplateSection] = field(default_factory=list)
    html_preview: str = ""
# ---------------------------------------------------------------------------
# Renderers (pure functions)
# ---------------------------------------------------------------------------
def _contact_line(r: OptimizedResume) -> str:
    c = r.contact
    bits = [b for b in (c.email, c.phone, c.location) if b]
    if c.linkedin:
        bits.append(f"LinkedIn: {c.linkedin}")
    if c.github:
        bits.append(f"GitHub: {c.github}")
    if c.portfolio:
        bits.append(c.portfolio)
    return " | ".join(bits)
def _experience_section(r: OptimizedResume) -> str:
    lines: list[str] = []
    for e in r.experience:
        header = e.title or "(role)"
        if e.company:
            header += f" - {e.company}"
        dates = ""
        if e.start_date or e.end_date:
            dates = f" ({e.start_date or '?'} - {e.end_date or 'Present'})"
        lines.append(f"{header}{dates}")
        for b in e.bullets:
            lines.append(f"  - {b}")
        lines.append("")
    return "\n".join(lines).rstrip()
def _education_section(r: OptimizedResume) -> str:
    lines: list[str] = []
    for ed in r.education:
        parts = [ed.degree]
        if ed.institution:
            parts.append(ed.institution)
        if ed.year:
            parts.append(ed.year)
        lines.append(" - ".join(p for p in parts if p))
        if ed.details:
            lines.append(f"  {ed.details}")
    return "\n".join(lines)
def _html_escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
def _wrap_html(name: str, contact: str, sections: list[TemplateSection]) -> str:
    """Build a self-contained HTML preview string (inline styles)."""
    section_html = ""
    for sec in sections:
        body_html = _html_escape(sec.body).replace("\n", "<br>")
        section_html += (
            f'<h2 style="font-size:12px;text-transform:uppercase;'
            f'letter-spacing:1px;border-bottom:1px solid #333;'
            f'margin:16px 0 6px 0;padding-bottom:2px;">'
            f"{_html_escape(sec.heading)}</h2>"
            f'<div style="font-size:13px;line-height:1.5;color:#222;">'
            f"{body_html}</div>"
        )
    return (
        '<div style="font-family:Calibri,Arial,sans-serif;max-width:760px;'
        'margin:0 auto;padding:24px;background:white;color:#111;">'
        f'<h1 style="margin:0;font-size:22px;font-weight:700;">'
        f"{_html_escape(name)}</h1>"
        f'<div style="font-size:12px;color:#444;margin-top:4px;">'
        f"{_html_escape(contact)}</div>"
        f"{section_html}"
        "</div>"
    )
# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------
def render_classic_ats(r: OptimizedResume) -> TemplateOutput:
    """
    Conservative, single-column ATS-friendly template.
    All sections visible, in canonical order.
    """
    contact = _contact_line(r)
    sections: list[TemplateSection] = []
    if r.summary:
        sections.append(TemplateSection("Professional Summary", r.summary))
    if r.skills:
        sections.append(TemplateSection("Skills", ", ".join(r.skills)))
    if r.experience:
        sections.append(
            TemplateSection("Experience", _experience_section(r))
        )
    if r.education:
        sections.append(TemplateSection("Education", _education_section(r)))
    if r.certifications:
        sections.append(
            TemplateSection("Certifications", "\n".join(r.certifications))
        )
    if r.projects:
        sections.append(TemplateSection("Projects", "\n".join(r.projects)))
    name = r.contact.full_name or "(Candidate)"
    return TemplateOutput(
        template_id="classic_ats",
        template_name="Classic ATS",
        sections=sections,
        html_preview=_wrap_html(name, contact, sections),
    )
def render_modern_ats(r: OptimizedResume) -> TemplateOutput:
    """
    Modern ATS template - skills band up top, then experience.
    Still single-column, fully parseable.
    """
    contact = _contact_line(r)
    sections: list[TemplateSection] = []
    if r.skills:
        sections.append(TemplateSection("Core Skills", " | ".join(r.skills)))
    if r.summary:
        sections.append(TemplateSection("Summary", r.summary))
    if r.experience:
        sections.append(
            TemplateSection("Professional Experience", _experience_section(r))
        )
    if r.education:
        sections.append(TemplateSection("Education", _education_section(r)))
    if r.certifications:
        sections.append(
            TemplateSection("Certifications", "\n".join(r.certifications))
        )
    name = r.contact.full_name or "(Candidate)"
    return TemplateOutput(
        template_id="modern_ats",
        template_name="Modern ATS",
        sections=sections,
        html_preview=_wrap_html(name, contact, sections),
    )
def render_minimal_ats(r: OptimizedResume) -> TemplateOutput:
    """
    Minimal ATS template - no decoration, dense, maximum signal.
    Best for senior roles where every word counts.
    """
    contact = _contact_line(r)
    sections: list[TemplateSection] = []
    if r.summary:
        sections.append(TemplateSection("Summary", r.summary))
    if r.skills:
        sections.append(TemplateSection("Skills", ", ".join(r.skills)))
    if r.experience:
        sections.append(
            TemplateSection("Experience", _experience_section(r))
        )
    if r.education:
        sections.append(TemplateSection("Education", _education_section(r)))
    name = r.contact.full_name or "(Candidate)"
    return TemplateOutput(
        template_id="minimal_ats",
        template_name="Minimal ATS",
        sections=sections,
        html_preview=_wrap_html(name, contact, sections),
    )
# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ResumeTemplate:
    """Public description of a template (used by GET /api/v1/templates)."""
    id: str
    name: str
    description: str
    render: Callable[[OptimizedResume], TemplateOutput]
_TEMPLATES: dict[str, ResumeTemplate] = {
    "classic_ats": ResumeTemplate(
        id="classic_ats",
        name="Classic ATS",
        description=(
            "Single-column, conservative layout. All sections visible. "
            "Best for traditional industries and first-pass ATS parsing."
        ),
        render=render_classic_ats,
    ),
    "modern_ats": ResumeTemplate(
        id="modern_ats",
        name="Modern ATS",
        description=(
            "Single-column with a prominent skills band. "
            "Best for tech and product roles where skills lead."
        ),
        render=render_modern_ats,
    ),
    "minimal_ats": ResumeTemplate(
        id="minimal_ats",
        name="Minimal ATS",
        description=(
            "Compact, no decoration, maximum keyword density. "
            "Best for senior roles and tight one-page constraints."
        ),
        render=render_minimal_ats,
    ),
}
def list_templates() -> list[ResumeTemplate]:
    """Return all registered templates (order stable)."""
    return list(_TEMPLATES.values())
def get_template(template_id: str) -> ResumeTemplate | None:
    """Look up a template by id, or None if not found."""
    return _TEMPLATES.get(template_id)
def render(template_id: str, resume: OptimizedResume) -> TemplateOutput:
    """
    Render a resume with the given template.
    Raises KeyError if template_id is unknown.
    """
    tpl = get_template(template_id)
    if tpl is None:
        raise KeyError(
            f"Unknown template: {template_id!r}. "
            f"Known: {sorted(_TEMPLATES.keys())}"
        )
    return tpl.render(resume)