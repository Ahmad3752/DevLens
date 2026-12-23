from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.constants.roles import MODULE_LABELS, ROLE_WEIGHTS
from app.schemas.cv import CandidateProfile, ModuleScore, ScoreSummary
from app.services.scoring.modules import score_one
from app.services.scoring.utils import grade, score_tier


def merge_scores(left: list[ModuleScore] | None, right: list[ModuleScore] | None) -> list[ModuleScore]:
    return (left or []) + (right or [])


class CVState(TypedDict, total=False):
    profile: CandidateProfile
    modules: Annotated[list[ModuleScore], merge_scores]
    summary: ScoreSummary


def _node(module_key: str):
    def run(state: CVState) -> dict[str, Any]:
        profile = state["profile"]
        max_score = ROLE_WEIGHTS[profile.target_role].get(module_key, 0)
        if max_score <= 0:
            return {"modules": []}
        return {"modules": [score_one(module_key, profile, max_score)]}
    return run


def summarizer(state: CVState) -> dict[str, Any]:
    profile = state["profile"]
    modules = sorted(state.get("modules", []), key=lambda m: m.max_score, reverse=True)
    module_score_total = round(sum(m.score for m in modules), 2)
    module_max_total = round(sum(m.max_score for m in modules), 2)
    total = round((module_score_total / module_max_total) * 100, 2) if module_max_total else 0.0
    overall_grade = grade(total)
    tier = score_tier(total)
    recommendation = str(tier["verdict"])

    strengths = []
    weaknesses = []
    recommendations = []
    for module in modules:
        if module.normalized_score >= 70:
            strengths.extend(module.evidence_found[:2])
        if module.normalized_score < 70:
            weaknesses.extend(module.missing_evidence[:2])
        recommendations.extend(module.recommendations[:1])

    summary = ScoreSummary(
        target_role=profile.target_role,
        overall_score=total,
        overall_grade=overall_grade,
        hiring_recommendation=recommendation,
        aggregate_confidence="high" if all(m.confidence != "low" for m in modules[:4]) else "medium",
        top_strengths=list(dict.fromkeys(strengths))[:6],
        top_weaknesses=list(dict.fromkeys(weaknesses))[:6],
        recommendations=list(dict.fromkeys(recommendations))[:6],
        summary_narrative=f"This CV scores {total}/100 for the selected role: {overall_grade}. {recommendation}. The result is calculated from summed module scores.",
        raw_summary_json={
            "module_count": len(modules),
            "module_score_total": module_score_total,
            "module_max_total": module_max_total,
            "raw_total_score": total,
        },
    )
    return {"summary": summary}


def _build_graph():
    graph = StateGraph(CVState)
    graph.add_node("summarizers", summarizer)
    graph.add_edge("summarizers", END)
    for key in MODULE_LABELS:
        graph.add_node(key, _node(key))
        graph.add_edge(START, key)
        graph.add_edge(key, "summarizers")
    return graph.compile()


_scoring_graph = _build_graph()


def run_scoring_graph(profile: CandidateProfile) -> tuple[list[ModuleScore], ScoreSummary]:
    result = _scoring_graph.invoke({"profile": profile, "modules": []})
    return result["modules"], result["summary"]
