from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from app.core.config import get_settings
from app.schemas import (
    BatchScreeningRequest,
    BatchScreeningResponse,
    DashboardOverviewResponse,
    UploadBatchResponse,
    UploadResumeResponse,
    RoleProfile,
    RolesResponse,
    ScreeningRequest,
    ScreeningResult,
    CandidateInput,
)
from app.services.analytics_store import AnalyticsStore
from app.services.dashboard import build_dashboard_overview
from app.services.exporter import CsvExporter
from app.services.profiles import get_profile, list_profiles
from app.services.resume_parser import ResumeParser, ResumeParserError
from app.services.screening_engine import ScreeningEngine

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
STATIC_DIR = BASE_DIR / "static"

settings = get_settings()
export_dir = Path(settings.export_dir)
if not export_dir.is_absolute():
    export_dir = PROJECT_ROOT / export_dir

analytics_path = Path(settings.analytics_path)
if not analytics_path.is_absolute():
    analytics_path = PROJECT_ROOT / analytics_path

engine = ScreeningEngine(settings=settings)
exporter = CsvExporter(export_dir=export_dir)
resume_parser = ResumeParser(max_upload_size_bytes=settings.max_upload_size_mb * 1024 * 1024)
analytics_store = AnalyticsStore(path=analytics_path)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="AI Resume Screening and Candidate Classification Platform.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _candidate_name_from_filename(file_name: str) -> str:
    stem = Path(file_name).stem.strip()
    cleaned = " ".join(stem.replace("_", " ").replace("-", " ").split())
    if not cleaned:
        return "Candidate"
    return cleaned[:120]


@app.get("/")
def root() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "shortlist_threshold": settings.shortlist_threshold,
        "review_threshold": settings.review_threshold,
        "export_dir": str(export_dir),
        "analytics_path": str(analytics_path),
        "max_upload_size_mb": settings.max_upload_size_mb,
    }


@app.get("/api/roles", response_model=RolesResponse)
def roles() -> RolesResponse:
    profiles = [
        RoleProfile(
            role_id=profile.role_id,
            title=profile.title,
            must_have=list(profile.must_have),
            nice_to_have=list(profile.nice_to_have),
            default_required_years=profile.default_required_years,
        )
        for profile in list_profiles()
    ]
    return RolesResponse(roles=profiles)


@app.post("/api/candidates/upload", response_model=UploadResumeResponse)
async def upload_candidate(
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
) -> UploadResumeResponse:
    payload = await file.read()
    file_name = file.filename or "resume.txt"
    try:
        resume_text = resume_parser.parse_bytes(file_name=file_name, payload=payload)
    except ResumeParserError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    candidate_name = name.strip() if name and name.strip() else _candidate_name_from_filename(file_name)
    try:
        candidate = CandidateInput(name=candidate_name, resume_text=resume_text)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return UploadResumeResponse(
        candidate=candidate,
        source_file=file_name,
        detected_chars=len(resume_text),
    )


@app.post("/api/candidates/upload-batch", response_model=UploadBatchResponse)
async def upload_candidates_batch(files: list[UploadFile] = File(...)) -> UploadBatchResponse:
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    candidates: list[CandidateInput] = []
    errors: list[str] = []
    for file in files:
        file_name = file.filename or "resume.txt"
        payload = await file.read()
        try:
            resume_text = resume_parser.parse_bytes(file_name=file_name, payload=payload)
            candidates.append(
                CandidateInput(
                    name=_candidate_name_from_filename(file_name),
                    resume_text=resume_text,
                )
            )
        except (ResumeParserError, ValidationError) as error:
            errors.append(f"{file_name}: {error}")

    return UploadBatchResponse(
        candidates=candidates,
        files_processed=len(candidates),
        files_failed=len(errors),
        errors=errors,
    )


@app.post("/api/screen/single", response_model=ScreeningResult)
def screen_single(payload: ScreeningRequest) -> ScreeningResult:
    try:
        profile = get_profile(payload.role_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    required_years = payload.required_years or profile.default_required_years
    return engine.evaluate(
        profile=profile,
        candidate=payload.candidate,
        required_years=required_years,
        job_description=payload.job_description,
    )


@app.post("/api/screen/batch", response_model=BatchScreeningResponse)
def screen_batch(payload: BatchScreeningRequest) -> BatchScreeningResponse:
    try:
        profile = get_profile(payload.role_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    required_years = payload.required_years or profile.default_required_years
    results = [
        engine.evaluate(
            profile=profile,
            candidate=candidate,
            required_years=required_years,
            job_description=payload.job_description,
        )
        for candidate in payload.candidates
    ]
    results.sort(key=lambda row: row.score, reverse=True)

    shortlisted = sum(1 for row in results if row.decision == "Shortlist")
    review = sum(1 for row in results if row.decision == "Review")
    rejected = sum(1 for row in results if row.decision == "Reject")
    export_file = exporter.export(payload.role_id, results) if payload.export_csv else None
    run_id = analytics_store.add_run(
        role_id=payload.role_id,
        required_years=required_years,
        job_description=payload.job_description,
        results=results,
    )

    return BatchScreeningResponse(
        run_id=run_id,
        role_id=payload.role_id,
        total_candidates=len(results),
        shortlisted=shortlisted,
        review=review,
        rejected=rejected,
        export_file=export_file,
        results=results,
    )


@app.get("/api/dashboard/overview", response_model=DashboardOverviewResponse)
def dashboard_overview() -> DashboardOverviewResponse:
    runs = analytics_store.load_runs()
    return build_dashboard_overview(runs)
