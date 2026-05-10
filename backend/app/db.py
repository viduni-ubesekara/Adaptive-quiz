from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

from app.config import MONGO_URI
from app.documents import AssessmentReport, Lesson, Question, Student, StudentResponse

_client: AsyncIOMotorClient | None = None


async def init_db() -> None:
    global _client
    if not MONGO_URI:
        raise RuntimeError("MONGO_URI is not set")

    _client = AsyncIOMotorClient(MONGO_URI)
    db = _client.get_default_database()
    await init_beanie(
        database=db,
        document_models=[Student, Lesson, Question, StudentResponse, AssessmentReport],
    )


async def close_db() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None
