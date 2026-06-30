# Eightfold AI Candidate Transformer

## Page 1: Project Summary

### Objective
Create a compact, production-ready recruitment data transformer that:
- ingests resumes and recruiter CSV data
- normalizes candidate fields
- merges duplicate profiles
- exposes a clean API for downstream use
- includes a separate external AI resume extraction agent

### Why this matters
- Reduces manual data cleanup
- Improves candidate profile consistency
- Enables recruiters to trust structured candidate data
- Keeps heavy AI parsing isolated from core API logic

### Core capabilities
- Resume text parsing
- Recruiter CSV ingestion
- Candidate normalization and validation
- Duplicate merge and canonical profile creation
- External resume extraction agent for PDF + AI parsing

---

## Page 2: Architecture & Data Flow

### System layout
- `api.py`: Main service entrypoint
- `src/`: Core business logic
  - `src/parsers/`
  - `src/services/`
  - `src/utils/`
  - `src/validators/`
- `external/resume-agent/`: Separate AI resume extractor
- `tests/`: Unit coverage for all key modules

### Short architecture diagram

```
Client/API Request
      |
      v
 +----------------+
 |  Main API      |
 |  (api.py)      |
 +--------+-------+
          |
  Parse   | Proxy heavy resume
          v
 +--------+--------+      +------------------------+
 | Local parsers   | ---> | External Resume Agent  |
 | (src/parsers)   |      | (external/resume-agent)|
 +--------+--------+      +------------------------+
          |
          v
 +--------+--------+
 | Normalization   |
 | (src/services)  |
 +--------+--------+
          |
          v
 +--------+--------+
 | Merge service   |
 +----------------+
          |
          v
 +----------------+
 | Final candidate |
 | profile output  |
 +----------------+
```

### Key flow
1. Receive resume or recruiter data request
2. Parse input locally if simple
3. If PDF or complex resume, forward to `external/resume-agent`
4. Normalize names, emails, phone, skills
5. Merge duplicate records into one canonical profile
6. Return structured JSON to client

---

## Page 3: Value, Testing, and Deployment

### Business value
- Faster candidate processing
- Cleaner data for hiring decisions
- Better support for automation and analytics
- Modular architecture ready for future upgrades

### Testing
- `tests/test_resume_parser.py`
- `tests/test_recruiter_csv_parser.py`
- `tests/test_merge_service.py`
- `tests/test_normalization_service.py`
- `tests/test_profile_service.py`
- `tests/test_etl_service.py`

### Deployment notes
- Python 3.11 recommended
- Use virtual environments for main app and external agent
- External agent runs separately on port `8090`
- Main API forwards resume extraction requests to `http://127.0.0.1:8090`

### Quick startup
- Main API: `python api.py`
- External agent: `python -m uvicorn main:app --host 127.0.0.1 --port 8090`

### Future improvements
- Add database persistence
- Add candidate scoring and ranking
- Add UI for resume upload and review
- Add more robust duplicate detection rules

---

**Note:** The `external/resume-agent/` path is included and is a key part of the solution.
