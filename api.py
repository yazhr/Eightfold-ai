"""
FastAPI backend for the Candidate Data Transformer.
Wraps existing pipeline logic and exposes it via REST endpoints.
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os
import tempfile
import shutil
import httpx
import io
try:
    import fitz  # PyMuPDF
except Exception:
    fitz = None

# Import your existing pipeline components
from src.services import build_candidate_profile_from_sources
from src.parsers.recruiter_csv_parser import parse_recruiter_csv
from src.parsers.resume_parser import parse_resume_text

# Initialize FastAPI app
app = FastAPI(title="Candidate Data Transformer API", version="1.0.0")

# Add CORS middleware for browser requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def read_root():
    """Serve the main HTML page"""
    if os.path.exists("templates/index.html"):
        return FileResponse("templates/index.html", media_type="text/html")
    return {"message": "Welcome to Candidate Data Transformer API"}


@app.post("/process-candidate")
async def process_candidate(
    csv_file: UploadFile = File(None),
    resume_file: UploadFile = File(None),
    github_username: str = Form(None),
):
    """
    Process candidate data from multiple sources and return merged profile.
    
    Parameters:
    - csv_file: CSV file with recruiter data
    - resume_file: Resume file (txt or pdf)
    - github_username: GitHub username or profile URL
    
    Returns:
    - Merged candidate profile JSON with all extracted and normalized data
    """
    
    recruiter_rows = []
    resume_text = None

    try:
        # DEBUG: Log what we received
        print(f"DEBUG: Received CSV file: {csv_file.filename if csv_file else 'None'}")
        print(f"DEBUG: Received Resume file: {resume_file.filename if resume_file else 'None'}")
        print(f"DEBUG: Received GitHub username or URL: {github_username}")
        
        # 1. Parse CSV file
        recruiter_rows = []
        if csv_file:
            csv_content = await csv_file.read()
            print(f"DEBUG: CSV content size: {len(csv_content)} bytes")
            
            # Write binary content to temp file in binary mode
            with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode='wb') as temp_csv:
                temp_csv.write(csv_content)
                temp_csv_path = temp_csv.name
            
            print(f"DEBUG: Temp file created at: {temp_csv_path}")

            try:
                candidate_obj = parse_recruiter_csv(temp_csv_path)
                # Convert Candidate dataclass to list of dicts for the pipeline
                from dataclasses import asdict
                recruiter_rows = [asdict(candidate_obj)]
                print(f"DEBUG: Successfully parsed CSV, got candidate: {candidate_obj.full_name}")
            except Exception as e:
                print(f"DEBUG: CSV parsing error: {str(e)}")
                raise HTTPException(status_code=400, detail=f"Error parsing CSV: {str(e)}")
            finally:
                if os.path.exists(temp_csv_path):
                    os.unlink(temp_csv_path)

        # 2. Parse resume file
        if resume_file:
            resume_content = await resume_file.read()
            print(f"DEBUG: Resume content size: {len(resume_content)} bytes")
            
            # For text files, decode directly
            if resume_file.filename.lower().endswith(".txt"):
                resume_text = resume_content.decode("utf-8", errors="ignore")
            else:
                # For PDFs, try to extract text
                try:
                    resume_text = resume_content.decode("utf-8", errors="ignore")
                except Exception as e:
                    resume_text = None

        # 3. Call your existing pipeline
        print(f"DEBUG: Calling build_candidate_profile_from_sources...")
        profile = build_candidate_profile_from_sources(
            recruiter_csv_rows=recruiter_rows,
            resume_text=resume_text,
            github_username_or_url=github_username,
        )
        print(f"DEBUG: Successfully built profile")

        return JSONResponse(content=profile)

    except HTTPException:
        raise
    except Exception as e:
        print(f"DEBUG: Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error processing candidate: {str(e)}"
        )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.post("/extract-resume-proxy")
async def extract_resume_proxy(resume_file: UploadFile = File(...)):
    """Proxy endpoint that forwards the resume file to the external resume-agent service.

    This keeps the resume extraction logic decoupled while enabling the web UI
    to call a single backend endpoint.
    """
    # Read file bytes
    file_bytes = await resume_file.read()

    # If uploaded file is not a PDF, try to convert text to a simple PDF
    send_filename = resume_file.filename or "resume.pdf"
    send_bytes = file_bytes
    send_content_type = resume_file.content_type or "application/octet-stream"

    if not send_filename.lower().endswith(".pdf"):
        # Prefer to convert text/plain to PDF using PyMuPDF if available
        if fitz is None:
            raise HTTPException(status_code=400, detail="Uploaded file is not a PDF and PyMuPDF is not installed to convert text to PDF.")

        try:
            try:
                text = file_bytes.decode("utf-8", errors="ignore")
            except Exception:
                text = str(file_bytes)

            doc = fitz.open()
            # Simple pagination: add pages of ~1500 chars
            chunk_size = 1500
            for i in range(0, len(text), chunk_size):
                page = doc.new_page()
                page.insert_text((72, 72), text[i : i + chunk_size], fontsize=11)

            send_bytes = doc.write()
            doc.close()
            send_filename = os.path.splitext(send_filename)[0] + ".pdf"
            send_content_type = "application/pdf"
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to convert uploaded text to PDF: {e}")

    async with httpx.AsyncClient(timeout=120.0) as client:
        files = {"resume": (send_filename, send_bytes, send_content_type)}
        try:
            resp = await client.post("http://127.0.0.1:8090/extract-resume", files=files)
        except httpx.RequestError as exc:
            raise HTTPException(status_code=502, detail=f"Resume-agent request failed: {exc}")

    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=f"Resume-agent error: {resp.text}")

    return JSONResponse(content=resp.json())


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)
