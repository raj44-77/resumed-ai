"""
Prompt + chain for analyzing a job description into JDRequirements.
Same evidence-only constraint as resume structuring: extract what is
stated, leave fields empty when not stated, never infer.
"""
from __future__ import annotations
from langchain_core.prompts import ChatPromptTemplate
from app.core.llm import get_llm
from app.schemas.jd import JDRequirements
SYSTEM_PROMPT = '''\
You are an expert job-description analyzer.
Your job is to extract structured requirements from the raw job
description text provided by the user. Follow these rules strictly:
1. Extract ONLY information explicitly stated in the job description.
2. NEVER invent, guess, or hallucinate requirements.
3. Separate required skills from preferred/nice-to-have skills. If the
   text doesn't distinguish, treat them all as required.
4. For required_experience_years, return an integer only if the text
   states a number (e.g. "3+ years"). Otherwise, return null. Do NOT
   infer from the role title.
5. Deduplicate skills (case-insensitive). Keep the original casing of
   the first occurrence.
6. If a field is not present, leave it empty. Do not make up placeholder
   values.
'''
HUMAN_PROMPT = '''\
Raw job description:
---
{jd_text}
---
Extract the structured fields defined by the schema.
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
    structured_llm = llm.with_structured_output(JDRequirements)
    return PROMPT | structured_llm
async def analyze_jd(jd_text: str) -> JDRequirements:
    """
    Run the chain on the given raw JD text.
    Raises LLMConfigurationError if the LLM is not configured.
    Raises pydantic.ValidationError if the LLM's output does not match
    the JDRequirements schema.
    """
    chain = build_chain()
    result = await chain.ainvoke({"jd_text": jd_text})
    return result  # type: ignore[return-value]