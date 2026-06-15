# Hiring AI Screener

AI project for resume classification and candidate ranking.

This project helps HR teams:
- classify candidates for specific roles,
- score resume/job-fit automatically,
- output `Shortlist / Review / Reject`,
- generate interview questions,
- export ranked results to CSV,
- upload CV files (`PDF/DOCX/TXT`) directly,
- monitor hiring insights from a dashboard.

## Features
- FastAPI backend with clean endpoints.
- Arabic/English keyword-based skill extraction.
- Batch candidate screening with ranking.
- CSV automation for hiring workflow.
- Resume upload and parsing (`/api/candidates/upload-batch`).
- Hiring analytics dashboard from historical runs.
- Simple web interface for HR teams.

## Quick Start
1. Create and activate a virtual environment:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

2. Install dependencies:
```powershell
pip install -r requirements.txt
```

3. Optional env setup:
```powershell
Copy-Item .env.example .env
```

4. Run the app:
```powershell
uvicorn app.main:app --reload
```

5. Open:
`http://127.0.0.1:8000`

## API Endpoints
- `GET /api/health`
- `GET /api/roles`
- `POST /api/candidates/upload`
- `POST /api/candidates/upload-batch`
- `POST /api/screen/single`
- `POST /api/screen/batch`
- `GET /api/dashboard/overview`

## Batch Screening Example
```json
{
  "role_id": "backend_engineer",
  "required_years": 3,
  "job_description": "Build Python APIs and optimize SQL queries",
  "export_csv": true,
  "candidates": [
    {
      "name": "Ahmed Ali",
      "resume_text": "Backend engineer with 4 years experience in Python, SQL, API design, Git and Docker."
    },
    {
      "name": "Sara Noor",
      "resume_text": "Frontend developer with React, HTML, CSS and JavaScript."
    }
  ]
}
```

## Decision Logic
Final score is calculated from:
- required skills match (55%),
- optional skills match (20%),
- years of experience fit (15%),
- job-description token similarity (10%).

Decisions:
- `Shortlist` if score >= `SHORTLIST_THRESHOLD` (default: 75)
- `Review` if score >= `REVIEW_THRESHOLD` (default: 55)
- `Reject` otherwise

## Project Structure
```text
app/
  core/config.py
  services/
    analytics_store.py
    dashboard.py
    resume_parser.py
    profiles.py
    screening_engine.py
    exporter.py
  static/index.html
  schemas.py
  main.py
data/exports/
data/screening_runs.json
tests/test_screening_engine.py
requirements.txt
```

## Run Tests
```powershell
python -m unittest discover -s tests -p "test_*.py"
```
