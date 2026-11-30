"""
Resumed AI - FastAPI application entrypoint.
Run locally (from backend/, venv active):
    uvicorn app.main:app --reload
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes_analysis import router as analysis_router
from app.api.routes_resume import router as resume_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
app = FastAPI(
    title="Resumed AI",
    description=(
        "Evidence-based ATS resume analyzer and optimizer. "
        "Upload a resume and a job description, get a JD match score, "
        "and generate an evidence-backed optimized resume."
    ),
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception_handlers(app)
# Mount routers
app.include_router(resume_router)
app.include_router(analysis_router)
@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    """Liveness probe. Returns 200 with a static body when the app is up."""
    return {"status": "ok"}