"""Assessment question routes."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.deps import StudentDep
from app.documents import AssessmentReport, Question
from app.utils import QUESTIONS_PER_LEVEL, document_legacy, pick_random

router = APIRouter()


@router.get("/{lesson_id}/adaptive/{student_id}")
async def get_adaptive_assessment_questions(lesson_id: str, student_id: str, _student: StudentDep):
    questions = await Question.find(Question.lessonId == lesson_id).sort(+Question.quizLevel, +Question.order).to_list()
    if not questions:
        return JSONResponse(
            status_code=404,
            content={"success": False, "message": f"No questions found for lesson: {lesson_id}"},
        )

    last_rows = (
        await AssessmentReport.find(
            AssessmentReport.studentId == student_id,
            AssessmentReport.lessonId == lesson_id,
        )
        .sort(-AssessmentReport.id)
        .limit(1)
        .to_list()
    )
    last_report = last_rows[0] if last_rows else None

    previous_weak_areas = list(last_report.weakAreas) if last_report and last_report.weakAreas else []
    previous_score = last_report.totalScore if last_report else None
    previous_session_id = last_report.sessionId if last_report else None

    bank_objs = {1: [], 2: [], 3: []}
    for q in questions:
        bank_objs[q.quizLevel].append(q)

    if previous_weak_areas:
        for lvl in (1, 2, 3):
            bank_objs[lvl].sort(
                key=lambda q: (
                    0 if q.conceptTag in previous_weak_areas else 1,
                )
            )
            weak_ones = [q for q in bank_objs[lvl] if q.conceptTag in previous_weak_areas]
            other_ones = [q for q in bank_objs[lvl] if q.conceptTag not in previous_weak_areas]
            guaranteed = weak_ones[:1]
            remaining = pick_random(other_ones, QUESTIONS_PER_LEVEL - len(guaranteed))
            bank_objs[lvl] = guaranteed + remaining

    session_objs = {
        1: bank_objs[1][:QUESTIONS_PER_LEVEL] if bank_objs[1] else [],
        2: bank_objs[2][:QUESTIONS_PER_LEVEL] if bank_objs[2] else [],
        3: bank_objs[3][:QUESTIONS_PER_LEVEL] if bank_objs[3] else [],
    }

    if not previous_weak_areas:
        session_objs[1] = pick_random(bank_objs[1], QUESTIONS_PER_LEVEL)
        session_objs[2] = pick_random(bank_objs[2], QUESTIONS_PER_LEVEL)
        session_objs[3] = pick_random(bank_objs[3], QUESTIONS_PER_LEVEL)

    session = {k: [document_legacy(q) for q in v] for k, v in session_objs.items()}
    total = sum(len(session[i]) for i in (1, 2, 3))

    return {
        "success": True,
        "lessonId": lesson_id,
        "isAdaptive": len(previous_weak_areas) > 0,
        "previousWeakAreas": previous_weak_areas,
        "previousScore": previous_score,
        "previousSessionId": previous_session_id,
        "bankSize": len(questions),
        "totalQuestions": total,
        "levels": {
            "level1": {"label": "Basic", "questions": session[1]},
            "level2": {"label": "Concept Understanding", "questions": session[2]},
            "level3": {"label": "Advanced / Application", "questions": session[3]},
        },
    }


@router.get("/{lesson_id}/level/{level}")
async def get_questions_by_level(lesson_id: str, level: str, _student: StudentDep):
    try:
        quiz_level = int(level, 10)
    except ValueError:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "Level must be 1, 2, or 3"},
        )

    if quiz_level not in (1, 2, 3):
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "Level must be 1, 2, or 3"},
        )

    questions = (
        await Question.find(Question.lessonId == lesson_id, Question.quizLevel == quiz_level)
        .sort(+Question.order)
        .to_list()
    )
    payload = [document_legacy(q) for q in questions]
    return {"success": True, "count": len(payload), "data": payload}


@router.get("/{lesson_id}")
async def get_assessment_questions(lesson_id: str, _student: StudentDep):
    questions = await Question.find(Question.lessonId == lesson_id).sort(+Question.quizLevel, +Question.order).to_list()
    if not questions:
        return JSONResponse(
            status_code=404,
            content={"success": False, "message": f"No questions found for lesson: {lesson_id}"},
        )

    bank = {1: [], 2: [], 3: []}
    for q in questions:
        bank[q.quizLevel].append(document_legacy(q))

    session = {
        1: pick_random(bank[1], QUESTIONS_PER_LEVEL),
        2: pick_random(bank[2], QUESTIONS_PER_LEVEL),
        3: pick_random(bank[3], QUESTIONS_PER_LEVEL),
    }

    total = sum(len(session[i]) for i in (1, 2, 3))
    return {
        "success": True,
        "lessonId": lesson_id,
        "bankSize": len(questions),
        "totalQuestions": total,
        "levels": {
            "level1": {"label": "Basic", "questions": session[1]},
            "level2": {"label": "Concept Understanding", "questions": session[2]},
            "level3": {"label": "Advanced / Application", "questions": session[3]},
        },
    }
