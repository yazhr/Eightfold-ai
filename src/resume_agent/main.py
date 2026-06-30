"""FastAPI application exposing the resume extraction endpoint.

This service accepts a single PDF resume and returns it as structured,
validated JSON. See agent.py for the extraction pipeline itself.
"""

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from agent import ResumeExtraction, process_resume

app = FastAPI(
    title="Resume Extraction Agent",
    description=(
        "Accepts a PDF resume and returns structured candidate data "
        "extracted by Google Gemini via LangChain."
    ),
    version="1.0.0",
)

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_CONTENT_TYPES = {"application/pdf", "application/octet-stream"}


@app.post(
    "/extract-resume",
    response_model=ResumeExtraction,
    status_code=status.HTTP_200_OK,
    summary="Extract structured data from a PDF resume",
)
async def extract_resume(resume: UploadFile = File(...)) -> ResumeExtraction:
    """Accept a PDF resume upload and return structured candidate data.

    Args:
        resume: The uploaded PDF file (multipart/form-data field name "resume").

    Returns:
        A validated ResumeExtraction object.

    Raises:
        HTTPException: for invalid input, empty/corrupted PDFs, or
            downstream extraction/validation failures.
    """
    if resume.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must be a PDF (content-type application/pdf).",
        )

    if not resume.filename or not resume.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must have a .pdf extension.",
        )

    file_bytes = await resume.read()

    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Uploaded file exceeds the 10 MB size limit.",
        )

    return process_resume(file_bytes)


@app.get("/health", summary="Liveness check")
async def health() -> JSONResponse:
    """Simple liveness check endpoint."""
    return JSONResponse(content={"status": "ok"})
