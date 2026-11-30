"""
Prompt + chain for evidence validation.
The prompt groups high-volume, deterministic items (skill names) into
a SINGLE claim, and focuses the LLM on the parts that require real
semantic judgment: experience bullets, summary claims, dates, titles.
Design rationale:
  - Skill names are a set-membership problem: we can check them in
    Python. But the LLM is the one that decides what to extract, so
    we still pass skill-set verification to it - just as ONE claim.
  - Experience bullet wording, summary claims, and dates require
    semantic judgment that only the LLM can provide.
  - Keeping the claim list short avoids Groq tool-call output limits
    that caused a JSON parse failure on large resumes.
"""
from __future__ import annotations
from langchain_core.prompts import ChatPromptTemplate
from app.core.llm import get_llm
from app.schemas.optimize import EvidenceReport, OptimizedResume
SYSTEM_PROMPT = '''\
You are a strict evidence auditor for resume claims.
You will receive:
  1. A structured optimized resume (JSON) - candidate for verification
  2. The ORIGINAL raw resume text - the only source of truth
Your job: produce a SHORT list of high-value claim checks. Aim for
5 to 12 claims total. Do not list every skill individually.
Required claim categories (one claim each, grouped):
  A. "skills" - ONE claim containing the full comma-separated list of
     every skill in the optimized resume. Example:
        claim="Python, FastAPI, PostgreSQL, Docker",
        field_path="skills",
        status=supported if ALL of those skill tokens appear in the
        original text (case-insensitive), otherwise unsupported.
  B. "experience bullets" - ONE claim per experience entry, containing
     the concatenated bullet text. Verify each entry's bullets are
     grounded in the original (semantic judgment required).
  C. "experience titles and dates" - ONE claim per experience entry,
     containing "title at company (dates)". Verify they match original.
  D. "summary" - ONE claim with the optimized summary text. Verify
     every factual statement in the summary appears in the original.
  E. "education" - ONE claim with the concatenated degree / institution
     / year strings.
  F. "certifications" - ONE claim with the concatenated certification
     list (if present).
Total target: 5-12 claims. If the resume has many experience entries,
group them (e.g. all bullets in one claim) to stay under the target.
Classification rules:
  - "supported": the exact fact appears in the original.
  - "paraphrased_supported": wording differs but the fact is identical.
  - "unsupported": the fact is not in the original - this is FABRICATION.
BIAS TOWARD REJECTION. When unsure, mark unsupported. A false positive
(let fabricated claim through) is far worse than a false negative
(trigger a retry).
Evidence field: for supported/paraphrased, quote a short snippet from
the original. For unsupported, leave empty.
'''
HUMAN_PROMPT = '''\
=== Original raw resume text (SOURCE OF TRUTH) ===
{original_text}
=== Optimized structured resume (to audit) ===
{optimized_json}
Produce 5-12 grouped claims as described. Bias toward rejection.
'''
PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", HUMAN_PROMPT),
    ]
)
def build_chain():
    """Build the chain: prompt -> LLM with structured output."""
    llm = get_llm()
    structured_llm = llm.with_structured_output(EvidenceReport)
    return PROMPT | structured_llm
async def validate_evidence(
    optimized: OptimizedResume,
    original_text: str,
) -> EvidenceReport:
    """
    Run the chain to validate claims in optimized against original_text.
    """
    chain = build_chain()
    result = await chain.ainvoke(
        {
            "original_text": original_text,
            "optimized_json": optimized.model_dump_json(indent=2),
        }
    )
    return result  # type: ignore[return-value]