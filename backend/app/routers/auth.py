
from fastapi import APIRouter, HTTPException, status

from app.core.deps import DB, USER_BY_ID_SQL, CurrentUser
from app.core.security import create_token, hash_password, verify_password
from app.schemas.user import LoginIn, LoginOut, RegisterIn, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

EMAIL_TAKEN_SQL = "SELECT user_id FROM users WHERE email = %(email)s"

INSERT_USER_SQL = """
INSERT INTO users (email, password_hash, full_name, phone)
VALUES (%(email)s, %(password_hash)s, %(full_name)s, %(phone)s)
"""

USER_BY_EMAIL_SQL = """
SELECT user_id, email, password_hash, full_name, phone, role, is_active, created_at
  FROM users
 WHERE email = %(email)s
"""


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterIn, db: DB):

    if await db.fetch_value(EMAIL_TAKEN_SQL, {"email": data.email}) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "This email is already registered")

    user_id = await db.insert(INSERT_USER_SQL, {
        "email": data.email,
        "password_hash": await hash_password(data.password),
        "full_name": data.full_name,
        "phone": data.phone,
    })
    await db.commit()
    return await db.fetch_one(USER_BY_ID_SQL, {"user_id": user_id})


@router.post("/login", response_model=LoginOut)
async def login(data: LoginIn, db: DB):
    user = await db.fetch_one(USER_BY_EMAIL_SQL, {"email": data.email})

    if user is None or not await verify_password(data.password, user["password_hash"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email or password is incorrect")

    if not user["is_active"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account has been disabled")

    return {"access_token": create_token(user), "token_type": "bearer", "user": user}


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return user
