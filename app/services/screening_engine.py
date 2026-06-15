from __future__ import annotations

import re
from collections.abc import Iterable

from app.core.config import Settings
from app.schemas import CandidateInput, ScreeningResult
from app.services.profiles import Profile

SKILL_PATTERNS: dict[str, tuple[str, ...]] = {
    "python": (r"\bpython\b", r"بايثون"),
    "sql": (r"\bsql\b", r"قواعد\s*البيانات"),
    "api": (r"\bapi\b", r"واجهات\s*برمجة"),
    "git": (r"\bgit\b",),
    "docker": (r"\bdocker\b",),
    "fastapi": (r"\bfastapi\b",),
    "aws": (r"\baws\b", r"amazon\s+web\s+services"),
    "redis": (r"\bredis\b",),
    "excel": (r"\bexcel\b",),
    "data-visualization": (r"data\s*visualization", r"تصور\s*البيانات"),
    "statistics": (r"statistics", r"احصاء", r"إحصاء"),
    "power-bi": (r"power\s*bi",),
    "tableau": (r"tableau",),
    "pandas": (r"\bpandas\b",),
    "javascript": (r"javascript", r"\bjs\b"),
    "html": (r"\bhtml\b",),
    "css": (r"\bcss\b",),
    "react": (r"\breact\b",),
    "typescript": (r"typescript",),
    "nextjs": (r"next\.?js",),
    "testing": (r"\btesting\b", r"اختبار"),
    "figma": (r"\bfigma\b",),
    "linux": (r"\blinux\b",),
    "ci/cd": (r"ci\s*/\s*cd",),
    "kubernetes": (r"kubernetes", r"\bk8s\b"),
    "terraform": (r"terraform",),
    "monitoring": (r"monitoring", r"observability"),
    "ux-research": (r"ux\s*research", r"بحث\s*المستخدم"),
    "wireframing": (r"wireframing", r"wireframe"),
    "prototyping": (r"prototyping", r"prototype"),
    "design-system": (r"design\s*system",),
    "adobe-xd": (r"adobe\s*xd",),
    "accessibility": (r"accessibility", r"\ba11y\b"),
    "user-testing": (r"user\s*testing", r"اختبار\s*المستخدم"),
}

YEARS_PATTERN = re.compile(r"(\d{1,2})\s*(?:\+)?\s*(?:years?|yrs?|سنوات|سنة)", re.IGNORECASE)
WORD_PATTERN = re.compile(r"[A-Za-z0-9\u0600-\u06FF]{2,}")


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _tokenize(text: str) -> set[str]:
    return set(WORD_PATTERN.findall(_normalize(text)))


def _extract_years(text: str) -> int:
    matches = [int(value) for value in YEARS_PATTERN.findall(text)]
    return max(matches) if matches else 0


def _extract_skills(text: str, expected_skills: Iterable[str]) -> set[str]:
    normalized = _normalize(text)
    found: set[str] = set()
    for skill in expected_skills:
        patterns = SKILL_PATTERNS.get(skill, (rf"\b{re.escape(skill)}\b",))
        if any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in patterns):
            found.add(skill)
    return found


def _safe_ratio(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 1.0
    return numerator / denominator


def _keyword_similarity(job_description: str, resume_text: str) -> float:
    if not job_description.strip():
        return 0.5
    job_tokens = _tokenize(job_description)
    resume_tokens = _tokenize(resume_text)
    if not job_tokens or not resume_tokens:
        return 0.0
    intersection = len(job_tokens & resume_tokens)
    union = len(job_tokens | resume_tokens)
    if union == 0:
        return 0.0
    return intersection / union


class ScreeningEngine:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _decision(self, score: float) -> str:
        if score >= self.settings.shortlist_threshold:
            return "Shortlist"
        if score >= self.settings.review_threshold:
            return "Review"
        return "Reject"

    def _interview_questions(self, profile: Profile, missing_must_have: list[str], score: float) -> list[str]:
        questions: list[str] = []
        for skill in missing_must_have[:3]:
            questions.append(f"Explain a project where you used {skill} and the impact you delivered.")
        if score < self.settings.shortlist_threshold:
            questions.append("Walk us through your strongest project and the measurable outcomes.")
        questions.append("How do you prioritize tasks when deadlines are tight and requirements change?")
        return questions[:5]

    def evaluate(
        self,
        profile: Profile,
        candidate: CandidateInput,
        required_years: int,
        job_description: str,
    ) -> ScreeningResult:
        must_set = set(profile.must_have)
        nice_set = set(profile.nice_to_have)
        all_expected = must_set | nice_set

        found = _extract_skills(candidate.resume_text, all_expected)
        found_must = sorted(found & must_set)
        found_nice = sorted(found & nice_set)
        missing_must = sorted(must_set - set(found_must))
        missing_nice = sorted(nice_set - set(found_nice))

        extracted_years = _extract_years(candidate.resume_text)

        must_score = _safe_ratio(len(found_must), len(must_set))
        nice_score = _safe_ratio(len(found_nice), len(nice_set))
        years_score = min(extracted_years / max(1, required_years), 1.0)
        context_score = _keyword_similarity(job_description, candidate.resume_text)

        score = round(
            100
            * (
                (0.55 * must_score)
                + (0.20 * nice_score)
                + (0.15 * years_score)
                + (0.10 * context_score)
            ),
            2,
        )

        decision = self._decision(score)

        summary = (
            f"Matched {len(found_must)}/{len(must_set)} required skills and "
            f"{len(found_nice)}/{len(nice_set)} optional skills. "
            f"Detected {extracted_years} years vs required {required_years} years."
        )

        return ScreeningResult(
            candidate_name=candidate.name,
            role_id=profile.role_id,
            score=score,
            decision=decision,
            matched_skills=sorted(found),
            missing_must_have=missing_must,
            missing_nice_to_have=missing_nice,
            extracted_years=extracted_years,
            summary=summary,
            interview_questions=self._interview_questions(profile, missing_must, score),
        )
