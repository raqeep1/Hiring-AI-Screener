from __future__ import annotations

from collections import Counter, defaultdict

from app.schemas import DashboardOverviewResponse, DashboardRoleStat, DecisionBreakdown, MissingSkillStat


def build_dashboard_overview(runs: list[dict]) -> DashboardOverviewResponse:
    if not runs:
        return DashboardOverviewResponse(
            total_runs=0,
            total_candidates=0,
            decision_breakdown=DecisionBreakdown(shortlisted=0, review=0, rejected=0),
            average_score=0.0,
            top_missing_skills=[],
            by_role=[],
        )

    total_candidates = 0
    shortlisted = 0
    review = 0
    rejected = 0
    score_sum = 0.0
    missing_counter: Counter[str] = Counter()

    role_accumulator: dict[str, dict[str, float | int]] = defaultdict(
        lambda: {"total": 0, "score_sum": 0.0, "shortlisted": 0, "review": 0, "rejected": 0}
    )

    for run in runs:
        role_id = str(run.get("role_id", "unknown"))
        for result in run.get("results", []):
            total_candidates += 1
            score = float(result.get("score", 0))
            decision = str(result.get("decision", "Reject"))
            score_sum += score
            role_accumulator[role_id]["total"] += 1
            role_accumulator[role_id]["score_sum"] += score

            if decision == "Shortlist":
                shortlisted += 1
                role_accumulator[role_id]["shortlisted"] += 1
            elif decision == "Review":
                review += 1
                role_accumulator[role_id]["review"] += 1
            else:
                rejected += 1
                role_accumulator[role_id]["rejected"] += 1

            for missing_skill in result.get("missing_must_have", []):
                if isinstance(missing_skill, str) and missing_skill.strip():
                    missing_counter[missing_skill.strip().lower()] += 1

    by_role = []
    for role_id, acc in role_accumulator.items():
        role_total = int(acc["total"]) or 1
        by_role.append(
            DashboardRoleStat(
                role_id=role_id,
                total_candidates=int(acc["total"]),
                average_score=round(float(acc["score_sum"]) / role_total, 2),
                shortlisted=int(acc["shortlisted"]),
                review=int(acc["review"]),
                rejected=int(acc["rejected"]),
            )
        )
    by_role.sort(key=lambda item: item.total_candidates, reverse=True)

    top_missing = [
        MissingSkillStat(skill=skill, count=count) for skill, count in missing_counter.most_common(8)
    ]

    return DashboardOverviewResponse(
        total_runs=len(runs),
        total_candidates=total_candidates,
        decision_breakdown=DecisionBreakdown(
            shortlisted=shortlisted,
            review=review,
            rejected=rejected,
        ),
        average_score=round(score_sum / max(1, total_candidates), 2),
        top_missing_skills=top_missing,
        by_role=by_role,
    )
