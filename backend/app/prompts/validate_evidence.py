"""
Prompt + chain for evidence validation.
Given an OptimizedResume (from the previous node) and the ORIGINAL
raw resume text, extract every factual claim from the optimized
resume and classify it against the original.
This is the audit step. It does NOT trust the structured resume
alone - it compares against the original raw text, so a claim
that slipped past structuring is still caught here.
Design principle (ADR-007): the validator is deliberately strict.
When in doubt, classify as unsupported. Fabrication must be
prevented, not tolerated.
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
Your job: for every factual claim in the optimized resume, decide
whether the claim is grounded in the original text.
Classification rules:
  - "supported": the exact fact appears in the original text. Example:
    optimized says "Python"; original contains "Python".
  - "paraphrased_supported": the wording differs but the underlying
    fact is identical. Example: optimized says "RESTful services";
    original says "REST APIs". The candidate DID build REST APIs;
    the re-phrasing is honest.
  - "unsupported": the fact is not in the original. Example:
    optimized says "Kubernetes"; original never mentions Kubernetes.
    This is FABRICATION.
Extract every claim you can find in these categories:
  - Each skill in the optimized skills list
  - Each job title in the optimized experience
  - Each company in the optimized experience
  - Each date / date range in the optimized experience
  - Each numeric metric (percentages, counts, durations) in bullets
  - Each certification
  - Each degree / institution in education
  - Any concrete claim in the summary (e.g. "5 years of experience")
BIAS TOWARD REJECTION. If you are unsure whether something is
grounded, mark it unsupported. The cost of a false positive (letting
a fabricated claim through) is far higher than a false negative
(triggering an unnecessary retry).
For each claim, provide:
  - claim: the exact text from the optimized resume
  - field_path: where it appears, e.g. "skills[2]" or "experience[0].title"
  - status: "supported" | "paraphrased_supported" | "unsupported"
  - evidence: for supported/paraphrased, a quoted snippet from the
    original text. For unsupported, leave empty.
For the aggregate counts (total_claims, supported,
paraphrased_supported, unsupported), they must match the actual
claims list length.
'''
HUMAN_PROMPT = '''\
=== Original raw resume text (SOURCE OF TRUTH) ===
{original_text}
=== Optimized structured resume (to audit) ===
{optimized_json}
Extract every claim from the optimized resume and classify each
against the original text. Bias toward rejection when uncertain.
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
    Run the chain to validate every claim in optimized against
    original_text. Returns an EvidenceReport with pass/fail and
    violations list.
    """
    chain = build_chain()
    result = await chain.ainvoke(
        {
            "original_text": original_text,
            "optimized_json": optimized.model_dump_json(indent=2),
        }
    )
    return result  # type: ignore[return-value]