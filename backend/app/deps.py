from typing import Annotated

import jwt
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, Header, HTTPException

from app.documents import Student
from app.utils import decode_token


async def protect(
    authorization: Annotated[str | None, Header()] = None,
) -> Student:
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(
            status_code=401,
            detail={"success": False, "message": "Not authorized, no token provided"},
        )

    try:
        oid = decode_token(token)
        student = await Student.get(ObjectId(oid))
    except (jwt.InvalidTokenError, InvalidId, ValueError, KeyError):
        raise HTTPException(
            status_code=401,
            detail={"success": False, "message": "Not authorized, token invalid"},
        )

    if not student:
        raise HTTPException(
            status_code=401,
            detail={"success": False, "message": "Student not found"},
        )

    return student


StudentDep = Annotated[Student, Depends(protect)]
