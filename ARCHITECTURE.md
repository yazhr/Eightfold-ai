# Web Application Architecture

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER BROWSER                              │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │           Web Interface (index.html)                       │ │
│  │  ┌──────────────────────────────────────────────────────┐ │ │
│  │  │ File Upload Form                                   │ │ │
│  │  │ • CSV File Input                                   │ │ │
│  │  │ • Resume File Input                                │ │ │
│  │  │ • GitHub Username Input                            │ │ │
│  │  │ [Process Candidate Button]                         │ │ │
│  │  └──────────────────────────────────────────────────────┘ │ │
│  │  ┌──────────────────────────────────────────────────────┐ │ │
│  │  │ Results Display (JSON)                             │ │ │
│  │  │ • Full Name                                        │ │ │
│  │  │ • Emails, Phone                                    │ │ │
│  │  │ • Skills, Experience                               │ │ │
│  │  │ • Provenance, Confidence                           │ │ │
│  │  └──────────────────────────────────────────────────────┘ │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────┬──────────────────────────────────────────┘
                          │ HTTP POST /process-candidate
                          │ (multipart/form-data)
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FastAPI Server (api.py)                       │
│                   http://127.0.0.1:8000                          │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ Routes:                                                    │ │
│  │ • GET / → Serve index.html                               │ │
│  │ • POST /process-candidate → Process files                │ │
│  │ • GET /health → {"status": "healthy"}                    │ │
│  └────────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ Request Handler: process_candidate()                     │ │
│  │ 1. Receive uploaded files                               │ │
│  │ 2. Parse CSV → Candidate object                         │ │
│  │ 3. Decode resume text                                   │ │
│  │ 4. Extract GitHub username                              │ │
│  │ 5. Call pipeline function                               │ │
│  │ 6. Return JSON response                                 │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────┬──────────────────────────────────────────┘
                          │ build_candidate_profile_from_sources()
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│              Data Transformation Pipeline                        │
│                  (src/services/etl_service.py)                   │
│                                                                  │
│  STEP 1: Extract Data                                           │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ • RecruiterCsvParser.parse() → Candidate               │   │
│  │ • ResumeParser.parse() → Candidate                     │   │
│  │ • GithubParser.parse() → Candidate                     │   │
│  └──────────────┬──────────────────────────────────────────┘   │
│                 │                                                │
│  STEP 2: Normalize Data                                         │
│  ┌──────────────▼──────────────────────────────────────────┐   │
│  │ • Clean emails, phones                                 │   │
│  │ • Standardize skills                                   │   │
│  │ • Normalize locations                                  │   │
│  │ • Extract experience                                   │   │
│  └──────────────┬──────────────────────────────────────────┘   │
│                 │                                                │
│  STEP 3: Merge Data                                             │
│  ┌──────────────▼──────────────────────────────────────────┐   │
│  │ • MergeService.merge()                                 │   │
│  │ • Combine from multiple sources                        │   │
│  │ • Track provenance (which source)                      │   │
│  │ • Resolve conflicts                                    │   │
│  └──────────────┬──────────────────────────────────────────┘   │
│                 │                                                │
│  STEP 4: Score & Finalize                                       │
│  ┌──────────────▼──────────────────────────────────────────┐   │
│  │ • ProfileService.generate_profile()                    │   │
│  │ • Calculate confidence scores per field                │   │
│  │ • Compute overall confidence                           │   │
│  │ • Return final Candidate object                        │   │
│  └──────────────┬──────────────────────────────────────────┘   │
│                 │                                                │
└─────────────────┼──────────────────────────────────────────────────┘
                  │ Return dict(Candidate)
                  │
    ┌─────────────┴──────────────┐
    │ JSON Serialization        │
    │ (handled by FastAPI)      │
    │                            │
    └─────────────┬──────────────┘
                  │
                  │ HTTP Response (200 OK)
                  │ Content-Type: application/json
                  ▼
         ┌────────────────────┐
         │ Browser receives  │
         │ JSON candidate    │
         │ profile           │
         │                   │
         │ JavaScript        │
         │ displays result   │
         │ in <pre> element  │
         └────────────────────┘
```

---

## Data Flow Example

### Input Files
```
CSV: test_candidates.csv
┌─────────────────────────────────┐
│ name,email,phone,company,title  │
│ Jane Doe,jane@example.com,...   │
└─────────────────────────────────┘

Resume: test_resume.txt
┌─────────────────────────────────┐
│ Name: Jane Doe                  │
│ Skills: Python, FastAPI, AWS    │
│ Experience: 5 years as Engineer │
└─────────────────────────────────┘

GitHub: octocat
┌─────────────────────────────────┐
│ (API fetches public profile)    │
│ Public repos: 8                 │
│ Languages: JavaScript, Python   │
└─────────────────────────────────┘
```

### Processing Pipeline
```
Parse CSV       Parse Resume      Fetch GitHub
     │                 │                │
     └─────────────────┼────────────────┘
                       │
                    Normalize
                   (clean data)
                       │
                    Merge
                   (combine)
                       │
                   Score & Track
                  (confidence)
                       │
                    Generate
                   JSON Output
```

### Output
```json
{
  "full_name": "Jane Doe",
  "emails": ["jane@example.com"],
  "phone": "+1-999-999-9999",
  "skills": ["Python", "FastAPI", "AWS", "JavaScript"],
  "experience": [{"title": "Engineer", "company": "Corp", ...}],
  "provenance": {
    "full_name": ["csv"],
    "emails": ["csv", "resume"],
    "skills": ["csv", "resume", "github"],
    "experience": ["resume"]
  },
  "confidence_score": {
    "full_name": 0.9,
    "emails": 0.85,
    "phone": 0.8,
    "skills": 0.88
  },
  "overall_confidence": 0.85
}
```

---

## Technology Stack

```
FRONTEND LAYER
├── HTML (templates/index.html)
├── CSS (inline styles)
└── JavaScript (Vanilla JS, no frameworks)

APPLICATION LAYER
├── FastAPI (api.py)
│   ├── Routing
│   ├── File upload handling
│   ├── CORS middleware
│   └── Request/Response handling
└── Uvicorn (ASGI server)
    ├── HTTP server
    ├── Port 8000
    └── Auto-reload support

BUSINESS LOGIC LAYER
├── ETL Service (src/services/etl_service.py)
├── CSV Parser (src/parsers/recruiter_csv_parser.py)
├── Resume Parser (src/parsers/resume_parser.py)
├── GitHub Parser (src/parsers/github_parser.py)
├── Normalization Service (src/services/normalization_service.py)
├── Merge Service (src/services/merge_service.py)
└── Profile Service (src/services/profile_service.py)

DATA MODELS
└── Candidate (src/models/candidate.py)
    ├── candidate_id
    ├── full_name
    ├── emails, phones
    ├── skills, experience
    ├── provenance
    ├── confidence_score
    └── overall_confidence
```

---

## File Upload Flow

```
Browser                    FastAPI              Pipeline
  │                           │                    │
  ├─ Select CSV file          │                    │
  │                           │                    │
  ├─ Select Resume file       │                    │
  │                           │                    │
  ├─ Enter GitHub username    │                    │
  │                           │                    │
  ├─ Click "Process"          │                    │
  │                           │                    │
  ├─ FormData created         │                    │
  │  (csv_file, resume_file,  │                    │
  │   github_username)        │                    │
  │                           │                    │
  ├─ fetch() POST request     │                    │
  ├──────────────────────────▶│                    │
  │                           │                    │
  │                           ├─ Save temp file   │
  │                           ├─ Parse CSV        │
  │                           ├─ Save temp file   │
  │                           ├─ Decode resume   │
  │                           │                    │
  │                           ├─ Call pipeline    │
  │                           ├───────────────────▶│
  │                           │                    │
  │                           │  Extract & Parse  │
  │                           │  Normalize        │
  │                           │  Merge            │
  │                           │  Score            │
  │                           │                    │
  │                           │◀─ Return profile ─┤
  │                           │                    │
  │                           ├─ Clean temp files │
  │                           │                    │
  │  JSON response            │                    │
  │◀──────────────────────────┤                    │
  │                           │                    │
  ├─ JavaScript parses JSON   │                    │
  │                           │                    │
  ├─ Display in <pre> element │                    │
  │                           │                    │
  └─ Show to user             │                    │
```

---

## Error Handling Flow

```
User Action
    │
    ├─ Select files
    │
    ├─ Click Process
    │
    ├─ API receives request
    │
    ├─ Validate inputs
    │   ├─ No files? → 400 Bad Request
    │   ├─ Invalid CSV? → 400 Bad Request
    │   ├─ Pipeline error? → 500 Error
    │
    ├─ If error:
    │   └─ Return error JSON
    │       └─ Browser displays error
    │
    └─ If success:
        ├─ Return 200 OK
        ├─ JSON response
        └─ Browser displays result
```

---

## Deployment Architecture (Optional)

```
┌─────────────┐
│   Browser   │
└──────┬──────┘
       │ HTTPS
       ▼
┌──────────────────────────┐
│  Azure App Service       │
│  or Container Apps       │
│  (runs api.py)           │
│  Port: 443 (HTTPS)       │
└──────┬───────────────────┘
       │
       ├─ All files & code
       ├─ FastAPI backend
       ├─ HTML templates
       └─ Environment variables
              (GitHub token, etc.)
```

This can be deployed to:
- Azure App Service
- Azure Container Apps
- AWS EC2 / ECS
- Google Cloud Run
- Heroku
- Any Docker-capable platform

---

## Key Integration Points

1. **CSV Parser** → Returns `Candidate` object
2. **Resume Parser** → Returns `Candidate` object
3. **GitHub Parser** → Returns `Candidate` object
4. **ETL Service** → Combines all sources
5. **Merge Service** → Creates unified profile
6. **Profile Service** → Adds confidence scores
7. **FastAPI** → Serializes to JSON
8. **Frontend** → Displays to user

---

## Performance Characteristics

| Operation | Time |
|-----------|------|
| CSV parsing | <100ms |
| Resume parsing | <200ms |
| GitHub API call | 500ms - 2s |
| Merging & scoring | <50ms |
| Total (all 3 sources) | 1-3 seconds |

---

This architecture ensures:
✅ Clean separation of concerns  
✅ Easy to test and debug  
✅ Scalable and maintainable  
✅ No breaking changes to pipeline  
✅ Production-ready error handling  
