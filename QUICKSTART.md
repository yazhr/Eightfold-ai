# Web App Quick Start Guide

## 5-Minute Setup

### Step 1: Install Dependencies

Open terminal in project folder and run:

```bash
pip install -r requirements.txt
```

### Step 2: Start the Backend

```bash
python api.py
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Step 3: Open the Web App

Open browser and go to:
```
http://127.0.0.1:8000/
```

## How to Use

### Example 1: Simple CSV Only

1. Create a file `test.csv`:
```csv
name,email,phone
John Doe,john@example.com,555-1234
```

2. Click "CSV File" → select `test.csv`
3. Click "Process Candidate"
4. See JSON output

### Example 2: CSV + Resume

1. Create `resume.txt`:
```
Name: John Doe
Skills: Python, JavaScript, SQL
Experience: 3 years as Software Engineer
```

2. Upload both `test.csv` + `resume.txt`
3. Click "Process Candidate"

### Example 3: All Sources (CSV + Resume + GitHub)

1. Upload CSV
2. Upload Resume
3. Type GitHub username: `octocat` (or any valid username)
4. Click "Process Candidate"

## API Testing (Advanced)

### Using curl

```bash
# Test health
curl http://127.0.0.1:8000/health

# Process with CSV only
curl -F "csv_file=@test.csv" http://127.0.0.1:8000/process-candidate

# Process with all sources
curl -F "csv_file=@test.csv" \
     -F "resume_file=@resume.txt" \
     -F "github_username=octocat" \
     http://127.0.0.1:8000/process-candidate
```

### Using Python requests

```python
import requests

files = {
    'csv_file': open('test.csv', 'rb'),
    'resume_file': open('resume.txt', 'rb'),
}
data = {'github_username': 'octocat'}

response = requests.post(
    'http://127.0.0.1:8000/process-candidate',
    files=files,
    data=data
)

print(response.json())
```

## Troubleshooting

### Backend won't start
- Check port 8000 is free: `netstat -an | findstr 8000`
- Try different port in `api.py` line: `port=8001`

### "File not found" error
- Ensure files exist before uploading
- Check file format (CSV must be valid, resume can be .txt or .pdf)

### No results shown
- Check browser console (F12) for errors
- Check backend terminal for error messages
- Make sure at least CSV file is selected

### Processing takes too long
- GitHub API might be slow
- Try without GitHub username first
- Check internet connection

## Next Steps

- ✅ Modify `templates/index.html` for custom styling
- ✅ Add more CSV columns by updating parsers
- ✅ Configure GitHub token for higher rate limits
- ✅ Deploy to Azure/AWS (see deployment section in WEB_APP_README.md)

## File Reference

- **`api.py`** - FastAPI backend (main entry point)
- **`templates/index.html`** - Web interface
- **`src/services/etl_service.py`** - Pipeline orchestration
- **`WEB_APP_README.md`** - Full documentation

---

Need help? Check `WEB_APP_README.md` for complete documentation.
