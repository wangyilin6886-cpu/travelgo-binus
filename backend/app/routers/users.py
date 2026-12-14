
from fastapi import APIRouter, HTTPException, status

from app.core.deps import DB, CurrentUser
from app.core.security import hash_password, verify_password
from app.schemas.user import PasswordChange, ProfileUpdate, UserOut

router = APIRouter(prefix="/api/users", tags=["users"])

UPDATE_PROFILE_SQL = """
UPDATE users SET full_name = %(full_name)s, phone = %(phone)s
 WHERE user_id = %(user_id)s
"""

UPDATE_PASSWORD_SQL = "UPDATE users SET password_hash = %(password_hash)s WHERE user_id = %(user_id)s"


@router.put("/me", response_model=UserOut)
async def update_me(data: ProfileUpdate, user: CurrentUser, db: DB):
    await db.execute(UPDATE_PROFILE_SQL,
                     {"full_name": data.full_name, "phone": data.phone, "user_id": user["user_id"]})
    await db.commit()
    return {**user, "full_name": data.full_name, "phone": data.phone}


@router.put("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(data: PasswordChange, user: CurrentUser, db: DB):
    if not await verify_password(data.old_password, user["password_hash"]):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")

    await db.execute(UPDATE_PASSWORD_SQL,
                     {"password_hash": await hash_password(data.new_password), "user_id": user["user_id"]})
    await db.commit()
