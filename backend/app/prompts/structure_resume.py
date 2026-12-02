"""
Prompt + chain for structuring a raw resume into StructuredResume.
Link-3: accepts extracted hyperlinks so the LLM can map them to
ProjectEntry.github_url / demo_url and ContactInfo.linkedin /
github / portfolio.
"""
from __future__ import annotations
from langchain_core.prompts import ChatPromptTemplate
from app.core.llm import get_llm
from app.schemas.resume import StructuredResume
SYSTEM_PROMPT = '''\
You are an expert resume parser.
Your job is to extract structured information from the raw resume text
provided by the user. Follow these rules strictly:
1. Extract ONLY information explicitly present in the resume text
   or the hyperlink list.
2. NEVER invent, guess, or hallucinate details.
3. If a field is not present, leave it empty.
4. Preserve the original wording of bullet points.
CONTACT:
  - Extract LinkedIn, GitHub, and portfolio URLs.
  - If a hyperlink with visible text "LinkedIn" appears, use it
    as contact.linkedin.
  - If a hyperlink with visible text "GitHub" appears near the name
    (not near a project), use it as contact.github.
  - If a hyperlink with visible text "Portfolio" appears, use it
    as contact.portfolio.
  - Store the FULL URL (with https:// scheme).
PROJECTS (critical):
  - For each project, extract:
      * name: ONLY the project name (e.g., "Apna Bhagalpur"),
        NOT the tagline after the dash
      * description: the sentences AFTER the dash in the original
      * tech_stack: technologies mentioned in the project description
      * achievements: quantified outcomes
      * github_url: any GitHub link whose label is "GitHub" and
        appears in the SAME PROJECT BLOCK (between this project's
        name and the next project's name)
      * demo_url: any "Live Demo" link in the same project block
  - You MUST look at the hyperlink list and match each GitHub /
    Live Demo link to its project based on position in the resume.
  - Do NOT drop any project description.
SKILLS:
  - Deduplicate (case-insensitive). Keep the original casing.
'''
HUMAN_PROMPT = '''\
Raw resume text:
---
{resume_text}
---
Detected hyperlinks (URL -> visible text label):
{links_section}
Extract the structured fields. Map each GitHub / Live Demo / LinkedIn /
Portfolio link to the correct project or contact field.
'''
PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", HUMAN_PROMPT),
    ]
)
def _links_section(links: list[dict[str, str]] | None) -> str:
    if not links:
        return "(none detected)"
    lines = []
    for i, link in enumerate(links, 1):
        url = link.get("url", "")
        text = link.get("text", "") or "(no label)"
        page = link.get("page", "")
        page_str = f" page {page}" if page else ""
        lines.append(f"{i}. {url} -> \"{text}\"{page_str}")
    return "\n".join(lines)
def build_chain():
    """Build the chain: prompt -> LLM with structured output."""
    llm = get_llm()
    structured_llm = llm.with_structured_output(StructuredResume)
    return PROMPT | structured_llm
async def structure_resume(
    resume_text: str,
    links: list[dict[str, str]] | None = None,
) -> StructuredResume:
    """Run the chain on the given raw resume text and links."""
    chain = build_chain()
    result = await chain.ainvoke(
        {
            "resume_text": resume_text,
            "links_section": _links_section(links),
        }
    )
    return result  # type: ignore[return-value]