from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import shutil
import os

# Assuming your existing logic is accessible via these imports
# Adjust import paths as necessary based on your project structure
from src.parsers.recruiter_csv_parser import RecruiterCsvParser
from src.parsers.resume_parser import ResumeParser
from src.parsers.github_parser import GithubParser
from src.services.etl_service import ETLService
from src.services.merge_service import MergeService
from src.services.normalization_service import NormalizationService
from src.services.profile_service import ProfileService

app = FastAPI()

# Configure CORS
origins = [
    "http://localhost",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allowing all for simplicity during development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models for Request/Response (if needed) ---
class CandidateProfileOutput(BaseModel):
    full_name: str
    emails: list[str]
    phone: str
    skills: list[str]
    experience: list[dict] # This might need a more detailed Pydantic model
    provenance: dict
    confidence_score: dict
    overall_confidence: float

# --- API Endpoints ---

@app.post("/upload-csv/")
async def upload_csv(file: UploadFile = File(...)):
    file_path = f"input/{file.filename}"
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"filename": file.filename, "message": "CSV uploaded successfully"}

@app.post("/upload-resume/")
async def upload_resume(file: UploadFile = File(...)):
    file_path = f"input/{file.filename}"
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    # Here you would typically call your resume text extraction logic
    # For now, just save the file and return success.
    return {"filename": file.filename, "message": "Resume uploaded successfully"}

@app.post("/process-candidate/", response_model=CandidateProfileOutput)
async def process_candidate(
    csv_file: UploadFile = File(None),
    resume_file: UploadFile = File(None),
    github_username: str = None
):
    # Initialize services (assuming they can be initialized without args or take config)
    recruiter_csv_parser = RecruiterCsvParser()
    resume_parser = ResumeParser()
    github_parser = GithubParser()
    etl_service = ETLService(recruiter_csv_parser, resume_parser, github_parser)
    normalization_service = NormalizationService()
    merge_service = MergeService()
    profile_service = ProfileService()

    candidate_data = {}

    # 1. Extract data
    if csv_file:
        csv_path = f"input/{csv_file.filename}"
        with open(csv_path, "wb") as buffer:
            shutil.copyfileobj(csv_file.file, buffer)
        csv_data = recruiter_csv_parser.parse(csv_path)
        if csv_data:
            candidate_data['csv'] = csv_data[0] # Assuming CSV has one candidate for simplicity
    
    if resume_file:
        resume_path = f"input/{resume_file.filename}"
        with open(resume_path, "wb") as buffer:
            shutil.copyfileobj(resume_file.file, buffer)
        resume_text = resume_parser.parse(resume_path) # Assuming parse extracts text
        if resume_text:
            candidate_data['resume'] = {"text": resume_text} # Wrap text in a dict or appropriate structure

    if github_username:
        github_data = github_parser.parse(github_username)
        if github_data:
            candidate_data['github'] = github_data

    if not candidate_data:
        raise HTTPException(status_code=400, detail="No candidate data provided for processing.")

    # 2. Normalize data
    normalized_data = normalization_service.normalize(candidate_data)

    # 3. Merge data
    merged_profile = merge_service.merge(normalized_data)

    # 4. Apply provenance tracking (assuming merge_service handles this or is a separate step)
    # This might be integrated into the merge_service or profile_service

    # 5. Calculate confidence scores
    # 6. Compute overall confidence
    final_profile = profile_service.generate_profile(merged_profile) # Assuming this also calculates confidence

    # Return final JSON candidate profile.
    return JSONResponse(content=final_profile)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
