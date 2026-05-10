"""Lesson routes."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.documents import Lesson
from app.utils import document_legacy

router = APIRouter()


@router.get("")
async def get_all_lessons():
    lessons = await Lesson.find(Lesson.isActive == True).sort(-Lesson.id).to_list()
    payload = [document_legacy(L) for L in lessons]
    return {"success": True, "count": len(payload), "data": payload}


@router.get("/{lesson_id}")
async def get_lesson_by_id(lesson_id: str):
    lesson = await Lesson.find_one(Lesson.lessonId == lesson_id)
    if not lesson:
        return JSONResponse(
            status_code=404,
            content={"success": False, "message": "Lesson not found"},
        )
    return {"success": True, "data": document_legacy(lesson)}
