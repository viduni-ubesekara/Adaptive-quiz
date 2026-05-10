"""Auth routes — register, login, profile."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.deps import StudentDep
from app.documents import LoginBody, RegisterBody, Student
from app.limiter import limiter
from app.utils import generate_token, hash_password, verify_password

router = APIRouter()


@router.post("/register")
@limiter.limit("10/minute")
async def register_student(request: Request, body: RegisterBody):
    if not body.studentId or not body.name or not body.email or not body.password:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "All fields are required"},
        )

    exists = await Student.find_one({"$or": [{"email": body.email.lower().strip()}, {"studentId": body.studentId}]})
    if exists:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "Student ID or Email already registered"},
        )

    student = Student(
        studentId=body.studentId,
        name=body.name,
        email=body.email.lower().strip(),
        password=hash_password(body.password),
        gradeLevel=body.gradeLevel or "Year 1",
    )
    await student.insert()

    return JSONResponse(
        status_code=201,
        content={
            "success": True,
            "message": "Registration successful",
            "data": {
                "_id": str(student.id),
                "studentId": student.studentId,
                "name": student.name,
                "email": student.email,
                "gradeLevel": student.gradeLevel,
                "token": generate_token(str(student.id)),
            },
        },
    )


@router.post("/login")
@limiter.limit("10/minute")
async def login_student(request: Request, body: LoginBody):
    if not body.email or not body.password:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "Email and password are required"},
        )

    student = await Student.find_one(Student.email == body.email.lower().strip())
    if not student or not verify_password(body.password, student.password):
        return JSONResponse(
            status_code=401,
            content={"success": False, "message": "Invalid email or password"},
        )

    return {
        "success": True,
        "message": "Login successful",
        "data": {
            "_id": str(student.id),
            "studentId": student.studentId,
            "name": student.name,
            "email": student.email,
            "gradeLevel": student.gradeLevel,
            "token": generate_token(str(student.id)),
        },
    }


@router.get("/profile")
async def get_profile(student: StudentDep):
    s = student.model_dump(mode="python")
    s["_id"] = str(student.id)
    s.pop("password", None)
    s.pop("id", None)
    return {"success": True, "data": s}
