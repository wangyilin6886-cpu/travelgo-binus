
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.database import Database, get_db
from app.core.security import decode_token

DB = Annotated[Database, Depends(get_db)]

bearer = HTTPBearer(auto_error=False)

USER_BY_ID_SQL = """
SELECT user_id, email, password_hash, full_name, phone, role, is_active, created_at
  FROM users
 WHERE user_id = %(user_id)s
"""


async def get_current_user(
    db: DB,
    cred: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> dict:
    if cred is None:
        raise HTTPException(401, "Please log in")

    try:
        payload = decode_token(cred.credentials)
    except jwt.PyJWTError:
        raise HTTPException(401, "Login expired, please log in again")

    user = await db.fetch_one(USER_BY_ID_SQL, {"user_id": int(payload["sub"])})
    if user is None or not user["is_active"]:
        raise HTTPException(401, "Account not found or disabled")
    return user


async def require_admin(user: Annotated[dict, Depends(get_current_user)]) -> dict:
    if user["role"] != "admin":
        raise HTTPException(403, "Admins only")
    return user


CurrentUser = Annotated[dict, Depends(get_current_user)]
AdminUser = Annotated[dict, Depends(require_admin)]
