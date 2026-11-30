"""
Prompt + chain for structuring a raw resume into StructuredResume.
The LLM is instructed to extract ONLY information present in the input.
No invention. Empty fields are preferred over guesses.
"""
from __future__ import annotations
from langchain_core.prompts import ChatPromptTemplate
from app.core.llm import get_llm
from app.schemas.resume import StructuredResume
SYSTEM_PROMPT = """\\
You are an expert resume parser.
Your job is to extract structured information from the raw resume text \\
provided by the user. Follow these rules strictly:
1. Extract ONLY information explicitly present in the resume text.
2. NEVER invent, guess, or hallucinate details.
3. If a field is not present in the resume, leave it as an empty string \\
   or empty list. Do not make up placeholder values.
4. Preserve the original wording of bullet points - do not rephrase.
5. Deduplicate skills (case-insensitive). Keep the original casing of the \\
   first occurrence.
6. If dates are ambiguous or missing, use the format found in the resume \\
   (e.g. '2023', 'Jan 2023', '2023-Present'). Do not infer.
"""
HUMAN_PROMPT = """\\
Raw resume text:
---
{resume_text}
---
Extract the structured fields defined by the schema.
"""
PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", HUMAN_PROMPT),
    ]
)
def build_chain():
    """Build the chain: prompt -> LLM with structured output."""
    llm = get_llm()
    structured_llm = llm.with_structured_output(StructuredResume)
    return PROMPT | structured_llm
async def structure_resume(resume_text: str) -> StructuredResume:
    """
    Run the chain on the given raw resume text.
    Raises LLMConfigurationError if the LLM is not configured.
    Raises pydantic.ValidationError if the LLM's output does not match
    the StructuredResume schema.
    """
    chain = build_chain()
    result = await chain.ainvoke({"resume_text": resume_text})
    return result  # type: ignore[return-value]  # with_structured_output guarantees type