"""Student response persistence."""

from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.deps import StudentDep
from app.documents import StudentResponse
from app.utils import document_legacy

router = APIRouter()


@router.post("")
async def save_response(_student: StudentDep, body: dict[str, Any]):
    student_id = body.get("studentId")
    lesson_id = body.get("lessonId")
    question_id = body.get("questionId")
    session_id = body.get("sessionId")
    if not student_id or not lesson_id or not question_id or not session_id:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "Missing required fields"},
        )

    resp = StudentResponse(
        studentId=str(student_id),
        lessonId=str(lesson_id),
        questionId=str(question_id),
        quizLevel=int(body.get("quizLevel", 1)),
        conceptTag=str(body.get("conceptTag", "")),
        selectedAnswer=str(body.get("selectedAnswer", "")),
        correctness=int(body.get("correctness", 0)),
        responseTime=float(body.get("responseTime", 0)),
        answerChanges=float(body.get("answerChanges", 0) or 0),
        attempts=float(body.get("attempts", 1) or 1),
        detectedExpression=str(body.get("detectedExpression", "neutral")),
        learningState=str(body.get("learningState", "partial_understanding")),
        hintUsed=bool(body.get("hintUsed", False)),
        sessionId=str(session_id),
    )
    await resp.insert()
    return JSONResponse(status_code=201, content={"success": True, "data": document_legacy(resp)})


@router.post("/bulk")
async def save_bulk_responses(_student: StudentDep, body: dict[str, Any]):
    responses = body.get("responses")
    if not isinstance(responses, list) or not len(responses):
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "responses array is required"},
        )

    docs: list[StudentResponse] = []
    for raw in responses:
        docs.append(
            StudentResponse(
                studentId=str(raw.get("studentId")),
                lessonId=str(raw.get("lessonId")),
                questionId=str(raw.get("questionId")),
                quizLevel=int(raw.get("quizLevel", 1)),
                conceptTag=str(raw.get("conceptTag", "")),
                selectedAnswer=str(raw.get("selectedAnswer", "")),
                correctness=int(raw.get("correctness", 0)),
                responseTime=float(raw.get("responseTime", 0)),
                answerChanges=float(raw.get("answerChanges", 0) or 0),
                attempts=float(raw.get("attempts", 1) or 1),
                detectedExpression=str(raw.get("detectedExpression", "neutral")),
                learningState=str(raw.get("learningState", "partial_understanding")),
                hintUsed=bool(raw.get("hintUsed", False)),
                sessionId=str(raw.get("sessionId")),
            )
        )

    await StudentResponse.insert_many(docs)
    saved_payload = [document_legacy(r) for r in docs]
    return JSONResponse(
        status_code=201,
        content={"success": True, "count": len(saved_payload), "data": saved_payload},
    )


@router.get("/{session_id}")
async def get_session_responses(session_id: str, _student: StudentDep):
    rows = (
        await StudentResponse.find(StudentResponse.sessionId == session_id)
        .sort(+StudentResponse.id)
        .to_list()
    )
    payload = [document_legacy(r) for r in rows]
    return {"success": True, "count": len(payload), "data": payload}
