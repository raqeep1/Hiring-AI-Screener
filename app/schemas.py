from __future__ import annotations

from pydantic import BaseModel, Field


class CandidateInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    resume_text: str = Field(min_length=40)


class RoleProfile(BaseModel):
    role_id: str
    title: str
    must_have: list[str]
    nice_to_have: list[str]
    default_required_years: int


class ScreeningRequest(BaseModel):
    role_id: str = Field(min_length=2)
    candidate: CandidateInput
    required_years: int | None = Field(default=None, ge=0, le=25)
    job_description: str = Field(default="", max_length=8000)


class BatchScreeningRequest(BaseModel):
    role_id: str = Field(min_length=2)
    candidates: list[CandidateInput] = Field(min_length=1, max_length=200)
    required_years: int | None = Field(default=None, ge=0, le=25)
    job_description: str = Field(default="", max_length=8000)
    export_csv: bool = True


class ScreeningResult(BaseModel):
    candidate_name: str
    role_id: str
    score: float
    decision: str
    matched_skills: list[str]
    missing_must_have: list[str]
    missing_nice_to_have: list[str]
    extracted_years: int
    summary: str
    interview_questions: list[str]


class BatchScreeningResponse(BaseModel):
    run_id: str | None = None
    role_id: str
    total_candidates: int
    shortlisted: int
    review: int
    rejected: int
    export_file: str | None
    results: list[ScreeningResult]


class RolesResponse(BaseModel):
    roles: list[RoleProfile]


class UploadResumeResponse(BaseModel):
    candidate: CandidateInput
    source_file: str
    detected_chars: int


class UploadBatchResponse(BaseModel):
    candidates: list[CandidateInput]
    files_processed: int
    files_failed: int
    errors: list[str]


class DecisionBreakdown(BaseModel):
    shortlisted: int
    review: int
    rejected: int


class DashboardRoleStat(BaseModel):
    role_id: str
    total_candidates: int
    average_score: float
    shortlisted: int
    review: int
    rejected: int


class MissingSkillStat(BaseModel):
    skill: str
    count: int


class DashboardOverviewResponse(BaseModel):
    total_runs: int
    total_candidates: int
    decision_breakdown: DecisionBreakdown
    average_score: float
    top_missing_skills: list[MissingSkillStat]
    by_role: list[DashboardRoleStat]
