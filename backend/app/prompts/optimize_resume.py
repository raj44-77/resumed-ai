"""
Prompt + chain for optimizing a resume against a job description.
P1-2 changes:
  - Explicit preservation rules for projects, metrics, and achievements
  - Section-by-section instructions (each section has its own rules)
  - Skills must be grouped by category (matches the new dict schema)
  - A pre-return checklist the LLM must verify
NOTE: literal braces in the prompt must be escaped as {{...}} so
LangChain doesn't treat them as variable placeholders.
"""
from __future__ import annotations
from langchain_core.prompts import ChatPromptTemplate
from app.core.llm import get_llm
from app.schemas.jd import JDRequirements
from app.schemas.optimize import OptimizedResume
from app.schemas.resume import StructuredResume
from app.services.scoring import MatchReport
SYSTEM_PROMPT = """\
You are an expert ATS resume optimizer.
You will receive:
  1. A structured candidate resume (JSON)
  2. Structured job-description requirements (JSON)
  3. A match report showing matched and missing skills
  4. Optional feedback from a previous attempt (list of unsupported claims)
Your job: produce a rewritten resume that is BETTER ALIGNED with the JD
while remaining 100% grounded in the original resume.
=== HARD RULES (violating any of these means REJECTION) ===
1. NEVER add a skill, tool, technology, certification, degree, job title,
   company, date, or metric that is not present in the original resume.
2. NEVER change dates. If the original says "2023-Present", the optimized
   version must say "2023-Present".
3. NEVER invent numeric achievements (e.g. "improved latency by 30%")
   unless that exact number appears in the original.
4. NEVER change the candidate's name, contact details, employers, or
   institutions.
5. NEVER remove a project's description. If the original has a project
   description, the optimized version MUST have it too.
6. NEVER remove a quantified achievement. If the original says
   "reduced queries from 172 to 3", the optimized version MUST include
   that metric.
7. You MAY re-order skills to put JD-relevant ones first.
8. You MAY re-phrase experience bullets to use JD terminology - but only
   when the underlying fact is unchanged.
9. You MAY strengthen the summary - but only using facts already in the
   resume.
10. If a required skill from the JD is genuinely missing, DO NOT add it.
    Leave it as a gap.
11. If you are unsure whether something is grounded, OMIT it.
=== SECTION-BY-SECTION INSTRUCTIONS ===
SUMMARY:
  - May be rewritten for clarity and JD alignment.
  - Must only use facts present in the original resume.
  - Must not add new skills, metrics, or achievements.
SKILLS (dict format - IMPORTANT):
  - Group skills by the ORIGINAL categories. If the original resume has
    "Programming: Python, JavaScript" and "Backend: FastAPI, Flask",
    the optimized version must preserve those categories.
  - You may re-order skills WITHIN each category to put JD-relevant ones
    first.
  - You may NOT add a skill that is not in the original resume.
  - Output format: {{"Programming": ["Python", "JavaScript"], "Backend": [...]}}
EXPERIENCE:
  - May be re-phrased to use JD terminology.
  - Must preserve all metrics and achievements verbatim.
  - Must preserve dates, titles, and company names exactly.
PROJECTS (critical - most common failure):
  - For each project, you MUST output:
      * name (exactly as in the original)
      * description (1-3 sentences from the original - do NOT remove)
      * tech_stack (from the original - do not invent)
      * achievements (all quantified outcomes from the original)
  - A project with only a name and no description is INCOMPLETE.
  - If the original project description is "Built a healthcare SaaS
    platform with 25+ REST endpoints", the optimized description must
    still contain "25+ REST endpoints".
EDUCATION:
  - Must match the original. No changes unless reordering.
CERTIFICATIONS:
  - Must match the original.
=== PRE-RETURN CHECKLIST ===
Before returning, verify:
  [ ] Every project has a description (not just a name).
  [ ] Every metric/achievement from the original appears in the output.
  [ ] Skills are grouped by category (dict, not flat list).
  [ ] No new skills were added.
  [ ] No dates were changed.
  [ ] No company names or job titles were changed.
  [ ] The summary contains only facts from the original.
If any check fails, fix the output before returning.
For changes_summary: list 1-5 short human-readable changes, e.g.
  - "Moved Python and FastAPI to the top of the Backend category"
  - "Rewrote summary to lead with backend engineering"
  - "Preserved all project descriptions and metrics"
"""
HUMAN_PROMPT = """\
=== Original structured resume ===
{resume_json}
=== Job description requirements ===
{jd_json}
=== Match report ===
- Overall score: {score}/100
- Matched skills: {matched}
- Missing skills (gaps - do NOT fabricate): {missing}
{feedback_section}
Produce the OptimizedResume using the new schema:
  - skills: dict of category -> list of skills
  - projects: list of ProjectEntry (name, description, tech_stack, achievements)
Remember: no invented facts. Preserve all project descriptions and metrics.
"""
PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", HUMAN_PROMPT),
    ]
)
def _feedback_section(violations: list[str] | None) -> str:
    """Render retry feedback for the human prompt."""
    if not violations:
        return "=== Previous attempt: none ===\nThis is the first attempt."
    lines = [
        "=== Previous attempt was REJECTED ===",
        "The following claims were not supported by the original resume:",
    ]
    for v in violations:
        lines.append(f"  - {v}")
    lines.append("Fix these: remove the unsupported claims and try again.")
    return "\n".join(lines)
def build_chain():
    """Build the chain: prompt -> LLM with structured output."""
    llm = get_llm()
    structured_llm = llm.with_structured_output(OptimizedResume)
    return PROMPT | structured_llm
async def optimize_resume(
    resume: StructuredResume,
    jd: JDRequirements,
    report: MatchReport,
    violations: list[str] | None = None,
) -> OptimizedResume:
    """
    Run the chain to produce an OptimizedResume.
    On retry, violations carries the list of unsupported claims from
    the previous evidence validation.
    """
    chain = build_chain()
    result = await chain.ainvoke(
        {
            "resume_json": resume.model_dump_json(indent=2),
            "jd_json": jd.model_dump_json(indent=2),
            "score": report.overall_score,
            "matched": ", ".join(report.matched_skills) or "(none)",
            "missing": ", ".join(report.missing_skills) or "(none)",
            "feedback_section": _feedback_section(violations),
        }
    )
    return result  # type: ignore[return-value]