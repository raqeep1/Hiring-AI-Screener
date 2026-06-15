from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    role_id: str
    title: str
    must_have: tuple[str, ...]
    nice_to_have: tuple[str, ...]
    default_required_years: int


PROFILES: dict[str, Profile] = {
    "backend_engineer": Profile(
        role_id="backend_engineer",
        title="Backend Engineer",
        must_have=("python", "sql", "api", "git"),
        nice_to_have=("docker", "fastapi", "aws", "redis"),
        default_required_years=2,
    ),
    "data_analyst": Profile(
        role_id="data_analyst",
        title="Data Analyst",
        must_have=("sql", "excel", "data-visualization", "statistics"),
        nice_to_have=("python", "power-bi", "tableau", "pandas"),
        default_required_years=2,
    ),
    "frontend_engineer": Profile(
        role_id="frontend_engineer",
        title="Frontend Engineer",
        must_have=("javascript", "html", "css", "react"),
        nice_to_have=("typescript", "nextjs", "testing", "figma"),
        default_required_years=2,
    ),
    "devops_engineer": Profile(
        role_id="devops_engineer",
        title="DevOps Engineer",
        must_have=("linux", "docker", "ci/cd", "git"),
        nice_to_have=("kubernetes", "terraform", "aws", "monitoring"),
        default_required_years=3,
    ),
    "ui_ux_designer": Profile(
        role_id="ui_ux_designer",
        title="UI/UX Designer",
        must_have=("figma", "ux-research", "wireframing", "prototyping"),
        nice_to_have=("design-system", "adobe-xd", "accessibility", "user-testing"),
        default_required_years=2,
    ),
}


def get_profile(role_id: str) -> Profile:
    normalized = role_id.strip().lower()
    if normalized not in PROFILES:
        available = ", ".join(sorted(PROFILES.keys()))
        raise ValueError(f"Unknown role_id '{role_id}'. Available: {available}")
    return PROFILES[normalized]


def list_profiles() -> list[Profile]:
    return [PROFILES[key] for key in sorted(PROFILES)]
