"""
Resume template registry with colored templates.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable
from app.schemas.optimize import OptimizedResume
@dataclass(frozen=True)
class TemplateSection:
    heading: str
    body: str
@dataclass(frozen=True)
class TemplateOutput:
    template_id: str
    template_name: str
    accent_color: str
    sections: list[TemplateSection] = field(default_factory=list)
    html_preview: str = ""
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
def _skills_text(r: OptimizedResume) -> str:
    if not r.skills:
        return ""
    return "\n".join(
        f"{cat}: {', '.join(items)}" for cat, items in r.skills.items() if items
    )
def _projects_text(r: OptimizedResume) -> str:
    if not r.projects:
        return ""
    lines = []
    for p in r.projects:
        if p.name:
            lines.append(p.name)
        if p.description:
            lines.append(f"  {p.description}")
        if p.tech_stack:
            lines.append(f"  Tech: {', '.join(p.tech_stack)}")
        for a in p.achievements:
            lines.append(f"  - {a}")
        lines.append("")
    return "\n".join(lines).rstrip()
def _experience_text(r: OptimizedResume) -> str:
    if not r.experience:
        return ""
    lines = []
    for e in r.experience:
        header = e.title or "(role)"
        if e.company:
            header += f" - {e.company}"
        if e.start_date or e.end_date:
            header += f" ({e.start_date or '?'} - {e.end_date or 'Present'})"
        lines.append(header)
        for b in e.bullets:
            lines.append(f"  - {b}")
        lines.append("")
    return "\n".join(lines).rstrip()
def _education_text(r: OptimizedResume) -> str:
    if not r.education:
        return ""
    lines = []
    for ed in r.education:
        parts = [ed.degree, ed.institution, ed.year]
        lines.append(" - ".join(p for p in parts if p))
        if ed.details:
            lines.append(f"  {ed.details}")
    return "\n".join(lines)
def _escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def _build_html(name: str, contact: str, sections: list[TemplateSection], accent: str) -> str:
    section_html = ""
    for sec in sections:
        body_html = _escape(sec.body).replace("\n", "<br>")
        section_html += (
            f'<h2 style="font-size:12px;text-transform:uppercase;letter-spacing:1px;'
            f'color:{accent};border-bottom:2px solid {accent};'
            f'margin:16px 0 6px 0;padding-bottom:3px;">'
            f"{_escape(sec.heading)}</h2>"
            f'<div style="font-size:13px;line-height:1.5;color:#222;">{body_html}</div>'
        )
    return (
        f'<div style="font-family:Calibri,Arial,sans-serif;max-width:760px;'
        f'margin:0 auto;padding:24px;background:white;color:#111;">'
        f'<h1 style="margin:0;font-size:24px;font-weight:700;color:{accent};">'
        f"{_escape(name)}</h1>"
        f'<div style="font-size:12px;color:#444;margin-top:4px;">{_escape(contact)}</div>'
        f'<div style="height:3px;background:{accent};margin:12px 0 8px 0;"></div>'
        f"{section_html}</div>"
    )
def render_classic_ats(r: OptimizedResume) -> TemplateOutput:
    accent = "#1e3a5f"
    name = r.contact.full_name or "(Candidate)"
    contact = _contact_line(r)
    sections = []
    if r.summary:
        sections.append(TemplateSection("Summary", r.summary))
    if r.skills:
        sections.append(TemplateSection("Skills", _skills_text(r)))
    if r.experience:
        sections.append(TemplateSection("Experience", _experience_text(r)))
    if r.projects:
        sections.append(TemplateSection("Projects", _projects_text(r)))
    if r.education:
        sections.append(TemplateSection("Education", _education_text(r)))
    if r.certifications:
        sections.append(TemplateSection("Certifications", "\n".join(r.certifications)))
    return TemplateOutput(
        template_id="classic_ats",
        template_name="Classic ATS",
        accent_color=accent,
        sections=sections,
        html_preview=_build_html(name, contact, sections, accent),
    )
def render_modern_ats(r: OptimizedResume) -> TemplateOutput:
    accent = "#0f766e"
    name = r.contact.full_name or "(Candidate)"
    contact = _contact_line(r)
    sections = []
    if r.skills:
        sections.append(TemplateSection("Core Skills", _skills_text(r)))
    if r.summary:
        sections.append(TemplateSection("Summary", r.summary))
    if r.experience:
        sections.append(TemplateSection("Experience", _experience_text(r)))
    if r.projects:
        sections.append(TemplateSection("Projects", _projects_text(r)))
    if r.education:
        sections.append(TemplateSection("Education", _education_text(r)))
    return TemplateOutput(
        template_id="modern_ats",
        template_name="Modern ATS",
        accent_color=accent,
        sections=sections,
        html_preview=_build_html(name, contact, sections, accent),
    )
def render_minimal_ats(r: OptimizedResume) -> TemplateOutput:
    accent = "#b45309"
    name = r.contact.full_name or ("(Candidate)")
    contact = _contact_line(r)
    sections = []
    if r.summary:
        sections.append(TemplateSection("Summary", r.summary))
    if r.skills:
        sections.append(TemplateSection("Skills", _skills_text(r)))
    if r.experience:
        sections.append(TemplateSection("Experience", _experience_text(r)))
    if r.projects:
        sections.append(TemplateSection("Projects", _projects_text(r)))
    if r.education:
        sections.append(TemplateSection("Education", _education_text(r)))
    return TemplateOutput(
        template_id="minimal_ats",
        template_name="Minimal ATS",
        accent_color=accent,
        sections=sections,
        html_preview=_build_html(name, contact, sections, accent),
    )
@dataclass(frozen=True)
class ResumeTemplate:
    id: str
    name: str
    description: str
    render: Callable[[OptimizedResume], TemplateOutput]
_TEMPLATES = {
    "classic_ats": ResumeTemplate(
        id="classic_ats",
        name="Classic ATS",
        description="Conservative navy layout. Best for traditional industries.",
        render=render_classic_ats,
    ),
    "modern_ats": ResumeTemplate(
        id="modern_ats",
        name="Modern ATS",
        description="Teal accent, skills-first. Best for tech and product roles.",
        render=render_modern_ats,
    ),
    "minimal_ats": ResumeTemplate(
        id="minimal_ats",
        name="Minimal ATS",
        description="Amber accent, compact. Best for senior roles.",
        render=render_minimal_ats,
    ),
}
def list_templates() -> list[ResumeTemplate]:
    return list(_TEMPLATES.values())
def get_template(template_id: str) -> ResumeTemplate | None:
    return _TEMPLATES.get(template_id)
def render(template_id: str, resume: OptimizedResume) -> TemplateOutput:
    tpl = get_template(template_id)
    if tpl is None:
        raise KeyError(f"Unknown template: {template_id!r}")
    return tpl.render(resume)