"""
Optimize endpoint.
"""
from __future__ import annotations
import json
from pathlib import Path
from fastapi import APIRouter
from app.core.config import settings
from app.core.exceptions import NotFoundError, ValidationError
from app.schemas.common import FileType
from app.schemas.optimize import (
    OptimizeRequest,
    OptimizeResponse,
    TemplateSummary,
)
from app.services.extraction import extract_text
from app.services.generation import generate
from app.templates.registry import get_template, list_templates, render
from app.workflows.graph import build_workflow
router = APIRouter(prefix="/api/v1", tags=["optimize"])
def _find_resume_file(resume_id: str) -> tuple[Path, FileType]:
    for ext, ftype in (("pdf", FileType.PDF), ("docx", FileType.DOCX)):
        candidate = settings.temp_dir / f"{resume_id}.{ext}"
        if candidate.exists():
            return candidate, ftype
    raise NotFoundError(f"Resume not found: {resume_id}")
def _load_links(resume_id: str) -> list[dict[str, str]]:
    path = settings.temp_dir / f"{resume_id}_links.json"
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
@router.get(
    "/templates",
    response_model=list[TemplateSummary],
    summary="List available resume templates",
)
async def get_templates() -> list[TemplateSummary]:
    return [
        TemplateSummary(id=t.id, name=t.name, description=t.description)
        for t in list_templates()
    ]
@router.post(
    "/optimize",
    response_model=OptimizeResponse,
    summary="Run the full workflow and return the optimized resume",
)
async def optimize(request: OptimizeRequest) -> OptimizeResponse:
    tpl = get_template(request.template_id)
    if tpl is None:
        raise ValidationError(f"Unknown template: {request.template_id!r}")
    path, file_type = _find_resume_file(request.resume_id)
    resume_text = extract_text(path.read_bytes(), file_type)
    links = _load_links(request.resume_id)
    graph = build_workflow()
    state: dict = {
        "raw_resume_text": resume_text,
        "raw_jd_text": request.jd_text.strip(),
        "links": links,
        "max_retries": settings.max_retries,
        "retry_count": 0,
    }
    result = await graph.ainvoke(state)
    if result.get("status") == "failed":
        raise ValidationError(
            f"Workflow failed: {result.get('error', 'unknown')}"
        )
    optimized = result.get("optimized_resume")
    evidence = result.get("evidence_report")
    report = result.get("match_report")
    if optimized is None or evidence is None or report is None:
        raise ValidationError(
            "Workflow completed but produced incomplete results"
        )
    template_output = render(request.template_id, optimized)
    stem = f"{request.resume_id}_optimized"
    try:
        generate(template_output, "pdf", settings.temp_dir, stem)
        generate(template_output, "docx", settings.temp_dir, stem)
    except Exception as exc:
        raise ValidationError(
            f"Document generation failed: {exc}"
        ) from exc
    return OptimizeResponse(
        optimized=optimized,
        evidence=evidence,
        match_report=report,
        template=TemplateSummary(
            id=tpl.id, name=tpl.name, description=tpl.description
        ),
        template_html=template_output.html_preview,
        workflow_status=result.get("status", "unknown"),
        retry_count=result.get("retry_count", 0),
    )