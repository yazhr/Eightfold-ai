"""Resume extraction agent.

This module owns the entire extraction pipeline:

    PDF bytes -> raw text (PyMuPDF) -> structured data (Gemini via LangChain)
    -> normalized + validated JSON (Pydantic)

It intentionally does ONE thing: turn a single resume PDF into a structured,
schema-validated representation. No merging, scoring, or multi-source
provenance logic lives here.
"""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import List, Optional

import fitz  # PyMuPDF
from dotenv import load_dotenv
from fastapi import HTTPException, status
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field, ValidationError
import re

load_dotenv()


def _normalize_model_name(model_name: Optional[str]) -> str:
    if not model_name:
        return ""
    normalized = model_name.strip()
    if normalized.lower().startswith("models/"):
        normalized = normalized.split("/", 1)[1]

    legacy_fallbacks = {
        "gemini-1.5-flash": "gemini-2.5-flash",
        "gemini-1.5-pro": "gemini-2.5-pro",
        "gemini-1.5-pro-preview": "gemini-2.5-pro",
        "gemini-2.0-flash": "gemini-2.5-flash",
        "gemini-2.0-flash-lite": "gemini-2.5-flash-lite",
    }
    if normalized.lower() in legacy_fallbacks:
        fallback = legacy_fallbacks[normalized.lower()]
        print(
            f"DEBUG: GEMINI_MODEL '{model_name}' is deprecated or unsupported; "
            f"falling back to '{fallback}'."
        )
        normalized = fallback

    return normalized

GEMINI_MODEL_NAME: str = _normalize_model_name(
    os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
)
GOOGLE_API_KEY: Optional[str] = os.getenv("GOOGLE_API_KEY")


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------


class Skill(BaseModel):
    """A single normalized skill extracted from the resume."""

    name: str = Field(description="Canonical, normalized skill name (e.g. 'TensorFlow').")
    source: str = Field(default="resume", description="Always 'resume' for this agent.")


class Experience(BaseModel):
    """A single work experience entry extracted from the resume."""

    title: Optional[str] = Field(default=None, description="Job title / role.")
    company: Optional[str] = Field(default=None, description="Employer / company name.")
    location: Optional[str] = Field(default=None, description="Job location, if mentioned.")
    start_date: Optional[str] = Field(default=None, description="Start date exactly as written in the resume.")
    end_date: Optional[str] = Field(default=None, description="End date as written in the resume, or 'Present'.")
    description: Optional[str] = Field(default=None, description="Summary of responsibilities / achievements.")
    source: str = Field(default="resume", description="Always 'resume' for this agent.")


class Education(BaseModel):
    """A single education entry extracted from the resume."""

    degree: Optional[str] = Field(default=None, description="Degree or qualification name.")
    field_of_study: Optional[str] = Field(default=None, description="Major / field of study.")
    institution: Optional[str] = Field(default=None, description="School / university name.")
    start_date: Optional[str] = Field(default=None, description="Start date exactly as written in the resume.")
    end_date: Optional[str] = Field(default=None, description="End date as written in the resume.")
    source: str = Field(default="resume", description="Always 'resume' for this agent.")


class Provenance(BaseModel):
    """Metadata describing where this extraction came from."""

    source: str = Field(default="resume")
    extracted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ResumeLLMOutput(BaseModel):
    """Schema requested directly from Gemini.

    Excludes fields the agent itself is responsible for generating
    (``candidate_id`` and ``provenance``), since the model should never be
    asked to invent an identifier or a timestamp.
    """

    full_name: Optional[str] = Field(default=None, description="Candidate's full name.")
    headline: Optional[str] = Field(
        default=None, description="Professional headline / title line, e.g. 'Senior Backend Engineer'."
    )
    emails: List[str] = Field(default_factory=list, description="All email addresses found in the resume.")
    phones: List[str] = Field(default_factory=list, description="All phone numbers found, as written.")
    location: Optional[str] = Field(default=None, description="Candidate's city/country location.")
    summary: Optional[str] = Field(default=None, description="Professional summary / objective section.")
    skills: List[Skill] = Field(default_factory=list, description="Normalized, deduplicated list of skills.")
    experience: List[Experience] = Field(
        default_factory=list, description="Work experience entries, most recent first."
    )
    education: List[Education] = Field(
        default_factory=list, description="Education entries, most recent first."
    )


class ResumeExtraction(ResumeLLMOutput):
    """Final, validated resume extraction returned by the API."""

    candidate_id: str = Field(description="Server-generated unique identifier for this extraction.")
    provenance: Provenance = Field(description="Extraction metadata.")


# ---------------------------------------------------------------------------
# Prompting
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a precise resume parsing engine. You will be given the raw \
text extracted from a single candidate's PDF resume. Your job is to read and \
understand the resume the way a careful human recruiter would, and convert it \
into the structured fields you have been asked to populate.

Follow these rules strictly:

1. ONLY use information that is explicitly present in the resume text. Never \
invent, guess, or infer facts that are not stated or clearly implied by the \
text (e.g. do not invent companies, dates, degrees, or contact details).
2. If a piece of information is missing, ambiguous, or not present in the \
resume, leave that field null (or an empty list for list fields). Do not \
fabricate placeholder values such as "N/A", "Unknown", or "example@email.com".
3. Identify resume sections by meaning, not by exact header text. Resumes use \
many different section titles (e.g. "Work History", "Professional \
Experience", "Employment" all mean work experience; "Academic Background", \
"Education" mean education; "Technical Skills", "Core Competencies", \
"Skills" all mean skills).
4. Extract ALL email addresses and ALL phone numbers found anywhere in the \
document, not just the first one.
5. The summary field should capture the candidate's own professional \
summary / objective / profile statement, if the resume has one. Do not \
write your own summary of the candidate.

SKILL NORMALIZATION (very important):
- Convert every skill to its single, canonical, widely recognized industry \
name. Examples of required normalizations:
    "ML" -> "Machine Learning"
    "Machine learning" -> "Machine Learning"
    "Tensor Flow" -> "TensorFlow"
    "Py Torch" -> "PyTorch"
    "JS" -> "JavaScript"
    "Node" -> "Node.js"
    "ReactJS" -> "React"
    "Fast API" -> "FastAPI"
    "C Sharp" -> "C#"
- Apply the same kind of normalization to any other skill using standard, \
well-known industry naming conventions, even if not listed above.
- Deduplicate skills: if the same underlying skill appears multiple times \
under different spellings/casing/abbreviations, include it only ONCE using \
its canonical name.
- Do not split a single skill into multiple entries and do not merge two \
distinct skills into one.

OUTPUT RULES:
- Return ONLY the structured data requested. Never include markdown \
formatting, code fences, explanations, or any text outside the requested \
structured output.
- Never hallucinate. When in doubt, prefer null/empty over a guess.
"""


# ---------------------------------------------------------------------------
# PDF text extraction
# ---------------------------------------------------------------------------


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract raw text from a PDF file's bytes using PyMuPDF.

    Raises:
        HTTPException: if the PDF cannot be opened/parsed, or contains no
            extractable text (e.g. a scanned image with no text layer).
    """
    try:
        document = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:  # PyMuPDF raises generic exceptions for bad files
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid or corrupted PDF file: {exc}",
        ) from exc

    try:
        page_texts = [page.get_text() for page in document]
    finally:
        document.close()

    resume_text = "\n".join(page_texts).strip()

    if not resume_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The PDF contains no extractable text (it may be empty or a scanned image).",
        )

    return resume_text


# ---------------------------------------------------------------------------
# Gemini (LangChain) extraction
# ---------------------------------------------------------------------------


def _build_llm() -> ChatGoogleGenerativeAI:
    """Construct the LangChain Gemini chat model.

    Raises:
        HTTPException: if no API key is configured.
    """
    if not GOOGLE_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="GOOGLE_API_KEY is not configured on the server.",
        )

    if not GEMINI_MODEL_NAME:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="GEMINI_MODEL is not configured on the server.",
        )

    # Explicitly log the effective model name for debugging.
    print(f"DEBUG: Using Gemini model: {GEMINI_MODEL_NAME}")

    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL_NAME,
        google_api_key=GOOGLE_API_KEY,
        temperature=0,
    )


def extract_resume_with_gemini(resume_text: str) -> ResumeLLMOutput:
    """Send resume text to Gemini and get back a validated ResumeLLMOutput.

    Uses LangChain's structured output binding so Gemini's response is
    parsed directly into the Pydantic schema, avoiding manual text parsing.

    Raises:
        HTTPException: if the Gemini call fails or returns data that does
            not match the expected schema.
    """
    llm = _build_llm()
    structured_llm = llm.with_structured_output(ResumeLLMOutput)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Resume text extracted from PDF:\n\n{resume_text}"),
    ]

    try:
        result = structured_llm.invoke(messages)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gemini extraction failed: {exc}",
        ) from exc

    if isinstance(result, ResumeLLMOutput):
        return result

    # Defensive fallback in case the LangChain integration returns a dict.
    try:
        return ResumeLLMOutput.model_validate(result)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gemini returned data that failed schema validation: {exc}",
        ) from exc


# ---------------------------------------------------------------------------
# Assembly + final validation
# ---------------------------------------------------------------------------


def build_resume_extraction(llm_output: ResumeLLMOutput) -> ResumeExtraction:
    """Combine the LLM output with agent-generated metadata and validate it.

    Raises:
        HTTPException: if the combined result fails Pydantic validation.
    """
    try:
        return ResumeExtraction(
            candidate_id=str(uuid.uuid4()),
            provenance=Provenance(),
            **llm_output.model_dump(),
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Final validation of extracted resume failed: {exc}",
        ) from exc


def process_resume(file_bytes: bytes) -> ResumeExtraction:
    """Run the full extraction pipeline on a resume PDF's raw bytes."""
    resume_text = extract_text_from_pdf(file_bytes)
    # If no Google API key is configured, or the model name is explicitly
    # set to "mock", return a lightweight mocked extraction so the agent
    # can be exercised end-to-end without calling Gemini.
    if not GOOGLE_API_KEY or GEMINI_MODEL_NAME == "mock":
        # Minimal best-effort parsing: first non-empty line as name,
        # extract emails via regex, leave other fields empty.
        first_line = next((ln.strip() for ln in resume_text.splitlines() if ln.strip()), None)
        emails = re.findall(r"[\w\.-]+@[\w\.-]+\.[a-zA-Z]{2,}", resume_text)

        llm_output = ResumeLLMOutput(
            full_name=first_line,
            emails=emails,
            phones=[],
            skills=[],
            experience=[],
            education=[],
        )
        return build_resume_extraction(llm_output)

    llm_output = extract_resume_with_gemini(resume_text)
    return build_resume_extraction(llm_output)
