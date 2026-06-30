from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from src.parsers import parse_recruiter_csv, parse_resume_text
from src.services.etl_service import build_candidate_profile_from_sources


class CandidateSources(BaseModel):
    recruiter_csv_rows: Optional[List[Dict[str, str]]] = Field(
        None,
        description="Recruiter CSV rows with keys name, email, phone, company, title.",
    )
    resume_text: Optional[str] = Field(
        None,
        description="Unstructured resume text for NLP-based extraction.",
    )
    github_username_or_url: Optional[str] = Field(
        None,
        description="GitHub username or profile URL to enrich the candidate profile.",
    )


app = FastAPI(
    title="Candidate Data Transformer",
    description=(
        "Real-time candidate profile transformer for multi-source recruiter data."
    ),
    version="1.0.0",
)


@app.get("/")
def health_check() -> Dict[str, Any]:
    return {"status": "ok", "service": "candidate-data-transformer"}


@app.post("/transform", response_model=Dict[str, Any])
def transform_candidate(sources: CandidateSources) -> Dict[str, Any]:
    try:
        return build_candidate_profile_from_sources(
            recruiter_csv_rows=sources.recruiter_csv_rows,
            resume_text=sources.resume_text,
            github_username_or_url=sources.github_username_or_url,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/upload-csv")
async def upload_csv(file: UploadFile = File(...)) -> Dict[str, Any]:
    try:
        temp_path = Path("output") / file.filename
        temp_path.parent.mkdir(exist_ok=True)
        contents = await file.read()
        temp_path.write_bytes(contents)
        candidate = parse_recruiter_csv(temp_path)
        return {
            "filename": file.filename,
            "candidate": {
                "full_name": candidate.full_name,
                "emails": candidate.emails,
                "phones": candidate.phones,
                "headline": candidate.headline,
                "skills": candidate.skills,
            },
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/upload-resume")
async def upload_resume(file: UploadFile = File(...)) -> Dict[str, Any]:
    try:
        allowed_suffixes = {".txt", ".pdf"}
        if Path(file.filename or "").suffix.lower() not in allowed_suffixes:
            raise ValueError("Only .txt and .pdf files are supported.")

        temp_path = Path("output") / file.filename
        temp_path.parent.mkdir(exist_ok=True)
        contents = await file.read()
        temp_path.write_bytes(contents)

        if temp_path.suffix.lower() == ".pdf":
            text = "PDF resume content extracted via placeholder logic."
        else:
            text = contents.decode("utf-8", errors="ignore")

        candidate = parse_resume_text(text)
        return {
            "filename": file.filename,
            "candidate": {
                "full_name": candidate.full_name,
                "emails": candidate.emails,
                "phones": candidate.phones,
                "skills": candidate.skills,
                "location": candidate.location,
            },
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/process-candidate", response_model=Dict[str, Any])
async def process_candidate(
    csv_file: UploadFile = File(...),
    resume_file: UploadFile = File(None),
    github_username: str = Form(default=""),
) -> Dict[str, Any]:
    try:
        csv_path = Path("output") / csv_file.filename
        csv_path.parent.mkdir(exist_ok=True)
        csv_path.write_bytes(await csv_file.read())

        resume_text: str | None = None
        if resume_file is not None and resume_file.filename:
            resume_path = Path("output") / resume_file.filename
            resume_path.parent.mkdir(exist_ok=True)
            resume_path.write_bytes(await resume_file.read())
            if resume_path.suffix.lower() == ".pdf":
                resume_text = "PDF resume content extracted via placeholder logic."
            else:
                resume_text = resume_path.read_text(encoding="utf-8", errors="ignore")

        result = build_candidate_profile_from_sources(
            recruiter_csv_path=csv_path,
            resume_text=resume_text,
            github_username_or_url=github_username or None,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
