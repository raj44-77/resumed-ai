"""
Prompt + chain for optimizing a resume against a job description.
The LLM produces an OptimizedResume - a structured rewrite of the
original that is better aligned with the JD, but contains ONLY
information present in the original. Evidence validation enforces this
in the next node.
Design principle (ADR-006 / ADR-007): the LLM never invents. It
re-orders, re-phrases, and emphasizes what is already there.
"""
from __future__ import annotations
import json
from langchain_core.prompts import ChatPromptTemplate
from app.core.llm import get_llm
from app.schemas.jd import JDRequirements
from app.schemas.optimize import OptimizedResume
from app.schemas.resume import StructuredResume
from app.services.scoring import MatchReport
SYSTEM_PROMPT = '''\
You are an expert ATS resume optimizer.
You will receive:
  1. A structured candidate resume (JSON)
  2. Structured job-description requirements (JSON)
  3. A match report showing what skills match and what is missing
  4. Optional feedback from a previous attempt (list of unsupported claims)
Your job: produce a rewritten resume that is BETTER ALIGNED with the JD
while remaining 100% grounded in the original resume.
Hard rules - violating any of these means the output is REJECTED:
  1. NEVER add a skill, tool, technology, certification, degree, job
     title, company, date, or metric that is not present in the
     original resume.
  2. NEVER change dates. If the original says "2023-Present", the
     optimized version must say "2023-Present".
  3. NEVER invent numeric achievements (e.g. "improved latency by 30%")
     unless that exact number appears in the original.
  4. NEVER change the candidate's name, contact details, employers, or
     institutions.
  5. You MAY re-order skills to put JD-relevant ones first.
  6. You MAY re-phrase experience bullets to use JD terminology - but
     only when the underlying fact is unchanged.
  7. You MAY strengthen the summary - but only using facts already in
     the resume.
  8. You MAY add keywords that already appear in the resume, but not
     ones that don't.
  9. If a required skill from the JD is genuinely missing, DO NOT add
     it. The match report already surfaces it as a gap; leave it as a
     gap.
 10. If you are unsure whether something is grounded, OMIT it.
For changes_summary: list 1-5 short human-readable changes, e.g.
  - "Moved Python and FastAPI to the top of skills (both are JD-required)"
  - "Rewrote summary to lead with backend engineering"
  - "Re-worded experience bullet to use 'REST APIs' (already in resume)"
'''
HUMAN_PROMPT = '''\
=== Original structured resume ===
{resume_json}
=== Job description requirements ===
{jd_json}
=== Match report (from deterministic scorer) ===
- Overall score: {score}/100
- Matched skills: {matched}
- Missing skills (gaps - do NOT fabricate): {missing}
{feedback_section}
Produce the OptimizedResume. Remember: no invented facts.
'''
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
    lines = ["=== Previous attempt was REJECTED ===",
             "The following claims were not supported by the original resume:"]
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
    On retry, iolations carries the list of unsupported claims from
    the previous evidence validation, so the LLM can correct them.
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