# Multi-Source Candidate Data Transformer - Web Application

A full-stack web application that transforms multi-source candidate data into unified, normalized profiles.

## Features

✅ **Web Frontend** - Simple HTML/CSS/JS interface for data input  
✅ **FastAPI Backend** - Modern Python API for data processing  
✅ **Multi-Source Support** - Integrates CSV, resume files, and GitHub profiles  
✅ **Data Normalization** - Cleans emails, phones, skills automatically  
✅ **Merge Engine** - Combines data from multiple sources  
✅ **Confidence Scoring** - Tracks data provenance and calculates confidence  
✅ **JSON Output** - Structured candidate profile with all extracted fields  

## Tech Stack

- **Frontend**: HTML, CSS, JavaScript (Vanilla)
- **Backend**: Python 3.11, FastAPI, Uvicorn
- **Data Processing**: Custom ETL pipeline with support for CSV, PDF/TXT resumes, GitHub API

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the Backend API

```bash
python api.py
```

This starts the FastAPI server on `http://127.0.0.1:8000`

Output:
```
INFO:     Started server process [XXXXX]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### 3. Open the Frontend

Open your browser and navigate to:
```
http://127.0.0.1:8000/
```

Or directly open the HTML file:
```
templates/index.html
```

## Usage

### Via Web UI

1. **Upload CSV File** (Required)
   - Click "CSV File" and select a CSV with candidate data
   - Expected columns: `name`, `email`, `phone`, `company`, `title`, etc.

2. **Upload Resume** (Optional)
   - Click "Resume File" and select a `.txt` or `.pdf` file
   - The system will extract text and parse relevant fields

3. **Enter GitHub Username** (Optional)
   - Type a GitHub username (e.g., `octocat`) or full profile URL
   - The API will fetch public GitHub profile data

4. **Click "Process Candidate"**
   - The backend processes all sources
   - Results display as formatted JSON below

### Example Input

**CSV File (candidates.csv):**
```csv
name,email,phone,company,title
Jane Doe,jane.doe@example.com,9876543210,Acme Corp,Backend Engineer
```

**Resume Content (resume.txt):**
```
Name: Jane Doe
Email: jane.doe@example.com
Phone: +1 415 555 0123
Location: San Francisco
Skills: Python, FastAPI, PostgreSQL
Experience: 5 years as Backend Engineer
```

**GitHub Username:** `jane-github-user`

### Example Output

```json
{
  "full_name": "Jane Doe",
  "emails": [
    "jane.doe@example.com"
  ],
  "phone": "+1-987-654-3210",
  "skills": [
    "Python",
    "FastAPI",
    "PostgreSQL"
  ],
  "experience": [
    {
      "title": "Backend Engineer",
      "company": "Acme Corp",
      "duration": "5 years"
    }
  ],
  "provenance": {
    "full_name": [
      "csv",
      "resume",
      "github"
    ],
    "emails": [
      "csv",
      "resume"
    ],
    "phone": [
      "csv",
      "resume"
    ],
    "skills": [
      "resume",
      "github"
    ]
  },
  "confidence_score": {
    "full_name": 0.95,
    "emails": 0.9,
    "phone": 0.85,
    "skills": 0.88
  },
  "overall_confidence": 0.89
}
```

## API Endpoints

### `GET /`
Returns the main HTML interface.

### `POST /process-candidate`
Processes candidate data from multiple sources.

**Request:**
```
Content-Type: multipart/form-data

Parameters:
- csv_file (file, optional): Recruiter CSV data
- resume_file (file, optional): Resume text/PDF
- github_username (string, optional): GitHub username or profile URL
```

**Response:**
```json
{
  "full_name": "string",
  "emails": ["string"],
  "phone": "string",
  "skills": ["string"],
  "experience": [{"title": "string", "company": "string", ...}],
  "provenance": {"field": ["source1", "source2", ...]},
  "confidence_score": {"field": number},
  "overall_confidence": number
}
```

**Error Responses:**
- `400 Bad Request` - Missing or invalid files/data
- `500 Internal Server Error` - Processing error

### `GET /health`
Health check endpoint. Returns `{"status": "healthy"}`.

## Project Structure

```
├── api.py                          # FastAPI backend entry point
├── main.py                         # Original CLI pipeline (for reference)
├── requirements.txt                # Python dependencies
├── templates/
│   └── index.html                  # Web UI (HTML + CSS + JS)
├── src/
│   ├── __init__.py
│   ├── api.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── candidate.py            # Data models
│   ├── parsers/
│   │   ├── __init__.py
│   │   ├── github_parser.py        # GitHub API parsing
│   │   ├── recruiter_csv_parser.py # CSV parsing
│   │   └── resume_parser.py        # Resume text extraction
│   ├── services/
│   │   ├── __init__.py
│   │   ├── etl_service.py          # ETL orchestration
│   │   ├── merge_service.py        # Data merging
│   │   ├── normalization_service.py # Data normalization
│   │   └── profile_service.py      # Profile generation
│   ├── utils/
│   │   ├── __init__.py
│   │   └── normalizer.py           # Normalization utilities
│   └── validators/
│       └── __init__.py
├── tests/                          # Unit tests
│   ├── test_etl_service.py
│   ├── test_github_parser.py
│   ├── test_merge_service.py
│   ├── test_normalization_service.py
│   ├── test_profile_service.py
│   ├── test_recruiter_csv_parser.py
│   └── test_resume_parser.py
├── config/                         # Configuration files
├── input/                          # Input file staging
└── output/                         # Output results
```

## Data Processing Pipeline

```
┌─────────────────────────────────┐
│   User Input (CSV + Resume)     │
└──────────────┬──────────────────┘
               │
    ┌──────────▼──────────┐
    │  Extract Data       │
    │  • CSV Parser       │
    │  • Resume Parser    │
    │  • GitHub API       │
    └──────────┬──────────┘
               │
    ┌──────────▼──────────────────┐
    │  Normalize Data             │
    │  • Clean emails/phones      │
    │  • Standardize skills       │
    │  • Format dates             │
    └──────────┬──────────────────┘
               │
    ┌──────────▼──────────────────┐
    │  Merge Data                 │
    │  • Combine sources          │
    │  • Track provenance         │
    │  • Resolve conflicts        │
    └──────────┬──────────────────┘
               │
    ┌──────────▼──────────────────┐
    │  Score & Finalize           │
    │  • Calculate confidence     │
    │  • Compute overall score    │
    │  • Generate profile         │
    └──────────┬──────────────────┘
               │
    ┌──────────▼──────────────────┐
    │  JSON Output                │
    └─────────────────────────────┘
```

## Configuration

### Environment Variables (Optional)

Create a `.env` file for GitHub API authentication:

```
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

This allows higher rate limits when fetching GitHub data.

### CSV Format

Expected CSV columns:
```
name,email,phone,company,title,location,skills
Jane Doe,jane@example.com,987-654-3210,Acme Corp,Engineer,SF,"Python, Java"
```

All columns except `name` are optional.

## Development

### Run Tests

```bash
pytest tests/
```

### Run with Auto-Reload

```bash
python api.py  # Uses reload=True by default
```

The server will restart when you modify files.

### Debug Mode

To enable detailed logging:

```bash
python api.py --log-level debug
```

## Troubleshooting

### Port Already in Use

If port 8000 is already in use, modify `api.py`:

```python
uvicorn.run(app, host="127.0.0.1", port=8001)
```

Then access: `http://127.0.0.1:8001`

### Resume Parsing Fails

For PDF files, ensure `pdfplumber` or equivalent is installed:

```bash
pip install pdfplumber
```

### GitHub API Rate Limit

Make sure to add a GitHub token:

```python
# In src/parsers/github_parser.py
os.environ['GITHUB_TOKEN'] = 'your_token_here'
```

### CORS Errors

If the frontend can't reach the backend, ensure:

1. Backend is running: `python api.py`
2. Frontend URL matches: `http://127.0.0.1:8000`
3. CORS is enabled (default in `api.py`)

## Future Enhancements

- [ ] Database persistence (PostgreSQL/MongoDB)
- [ ] User authentication & profiles
- [ ] Batch processing multiple candidates
- [ ] Advanced skill matching
- [ ] Real-time progress updates (WebSockets)
- [ ] Export to PDF/Excel
- [ ] Integration with ATS systems
- [ ] API key authentication

## License

MIT

## Support

For issues or questions, refer to the original CLI implementation in `main.py` for reference.

---

**Happy candidate profiling! 🚀**
