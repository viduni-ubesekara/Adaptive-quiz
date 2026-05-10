"""Report generation — mirrors reportController logic."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.deps import StudentDep
from app.documents import AssessmentReport, StudentResponse
from app.utils import document_legacy

router = APIRouter()


def _mode(arr: list) -> str:
    if not arr:
        return "neutral"
    freq: dict[str, int] = {}
    for v in arr:
        k = v or "neutral"
        freq[k] = freq.get(k, 0) + 1
    return max(freq, key=lambda x: freq[x])


def _summary(total_score: float, weak_areas: list[str], hint_count: int) -> str:
    if total_score >= 85:
        return (
            "Excellent performance! You answered "
            f"{round(total_score)}% of questions correctly with strong understanding."
        )
    if total_score >= 60:
        weak = f" Review the following concepts: {', '.join(weak_areas)}." if weak_areas else ""
        return f"Good effort! You scored {round(total_score)}%.{weak} Keep practicing to strengthen understanding."
    return (
        f"You scored {round(total_score)}%. Several concepts need revision: {', '.join(weak_areas)}. "
        f"{hint_count} hints were used during the assessment."
    )


@router.get("/all")
async def get_all_reports(lessonId: str | None = None):
    if lessonId:
        reps = (
            await AssessmentReport.find(AssessmentReport.lessonId == lessonId)
            .sort(-AssessmentReport.id)
            .to_list()
        )
    else:
        reps = await AssessmentReport.find_all().sort(-AssessmentReport.id).to_list()

    payload = [document_legacy(r) for r in reps]
    return {"success": True, "count": len(payload), "data": payload}


@router.get("/history/{student_id}")
async def get_student_history(student_id: str, _student: StudentDep):
    reps = (
        await AssessmentReport.find(AssessmentReport.studentId == student_id)
        .sort(-AssessmentReport.id)
        .to_list()
    )
    payload = [document_legacy(r) for r in reps]
    return {"success": True, "count": len(payload), "data": payload}


@router.get("/progress/{student_id}/{lesson_id}")
async def get_progress_over_time(student_id: str, lesson_id: str, _student: StudentDep):
    reps = (
        await AssessmentReport.find(
            AssessmentReport.studentId == student_id,
            AssessmentReport.lessonId == lesson_id,
        )
        .sort(+AssessmentReport.id)
        .to_list()
    )
    if not reps:
        return {"success": True, "count": 0, "data": []}

    timeline: list[dict] = []
    for idx, r in enumerate(reps):
        prev = reps[idx - 1] if idx > 0 else None
        score_delta = round(float(r.totalScore) - float(prev.totalScore), 1) if prev else None

        improved_concepts: list[str] = []
        persistent_weak: list[str] = []
        if prev and prev.weakAreas:
            for area in prev.weakAreas:
                current_score = (
                    r.conceptPerformance.get(area) if isinstance(r.conceptPerformance, dict) else None
                )
                if current_score is not None and current_score >= 60:
                    improved_concepts.append(area)
                else:
                    persistent_weak.append(area)

        timeline.append(
            {
                "sessionIndex": idx + 1,
                "sessionId": r.sessionId,
                "date": r.model_dump(mode="python").get("createdAt"),
                "totalScore": r.totalScore,
                "scoreDelta": score_delta,
                "weakAreas": list(r.weakAreas or []),
                "improvedConcepts": improved_concepts,
                "persistentWeakAreas": persistent_weak,
                "hintUsageCount": r.hintUsageCount,
                "totalTime": r.totalTime,
            }
        )

    return {"success": True, "count": len(timeline), "data": timeline}


@router.get("/{student_id}/{lesson_id}")
async def get_report(student_id: str, lesson_id: str, _student: StudentDep, sessionId: str | None = None):
    q: dict = {"studentId": student_id, "lessonId": lesson_id}
    if sessionId:
        q["sessionId"] = sessionId

    responses = await StudentResponse.find(q).sort(+StudentResponse.id).to_list()
    if not responses:
        return JSONResponse(
            status_code=404,
            content={"success": False, "message": "No responses found for this student and lesson"},
        )

    total_correct = sum(1 for r in responses if r.correctness == 1)
    total_score = (total_correct / len(responses)) * 100

    level_groups: dict[int, list] = {1: [], 2: [], 3: []}
    for r in responses:
        level_groups[r.quizLevel].append(r)

    level_scores: dict[str, float] = {}
    for lvl in (1, 2, 3):
        group = level_groups[lvl]
        if group:
            corr = sum(1 for x in group if x.correctness == 1)
            level_scores[str(lvl)] = round((corr / len(group)) * 100, 1)

    concept_groups: dict[str, list] = {}
    for r in responses:
        concept_groups.setdefault(r.conceptTag, []).append(r)

    concept_performance: dict[str, float] = {}
    for tag, group in concept_groups.items():
        corr = sum(1 for x in group if x.correctness == 1)
        concept_performance[tag] = round((corr / len(group)) * 100, 1)

    all_exprs = [r.detectedExpression for r in responses]
    expression_frequency: dict[str, int] = {}
    for e in all_exprs:
        expression_frequency[e] = expression_frequency.get(e, 0) + 1
    most_common_expression = _mode(all_exprs)

    weak_areas = [tag for tag, score in concept_performance.items() if score < 60]
    hint_usage_count = sum(1 for r in responses if r.hintUsed)
    total_time = round(sum(float(r.responseTime or 0) for r in responses), 1)

    learning_state_distribution: dict[str, int] = {}
    for r in responses:
        st = r.learningState or "partial_understanding"
        learning_state_distribution[st] = learning_state_distribution.get(st, 0) + 1

    progress_summary = _summary(total_score, weak_areas, hint_usage_count)
    latest_sid = responses[-1].sessionId
    resolved_session = sessionId or latest_sid

    rep = await AssessmentReport.find_one(AssessmentReport.sessionId == resolved_session)
    report_data_kwargs = dict(
        studentId=student_id,
        lessonId=lesson_id,
        sessionId=resolved_session,
        totalScore=round(total_score, 1),
        levelScores=level_scores,
        conceptPerformance=concept_performance,
        mostCommonExpression=most_common_expression,
        expressionFrequency=expression_frequency,
        weakAreas=weak_areas,
        progressSummary=progress_summary,
        hintUsageCount=hint_usage_count,
        learningStateDistribution=learning_state_distribution,
        totalTime=total_time,
    )

    if rep:
        for k, v in report_data_kwargs.items():
            setattr(rep, k, v)
        await rep.save()
    else:
        rep = AssessmentReport(**report_data_kwargs)
        await rep.insert()

    merged = document_legacy(rep)
    merged["responses"] = [document_legacy(x) for x in responses]
    return {"success": True, "data": merged}
