
from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints



def check_bcrypt_limit(password: str) -> str:
    if len(password.encode()) > 72:
        raise ValueError("Password is too long")
    return password


NewPassword = Annotated[str, Field(min_length=8, max_length=64), AfterValidator(check_bcrypt_limit)]
CurrentPassword = Annotated[str, Field(min_length=1), AfterValidator(check_bcrypt_limit)]
FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)] | None



class RegisterIn(BaseModel):
    email: EmailStr
    password: NewPassword
    full_name: FullName
    phone: Phone = None


class LoginIn(BaseModel):
    email: str
    password: CurrentPassword


class ProfileUpdate(BaseModel):
    full_name: FullName
    phone: Phone = None


class PasswordChange(BaseModel):
    old_password: CurrentPassword
    new_password: NewPassword



class UserOut(BaseModel):
    user_id: int
    email: str
    full_name: str
    phone: str | None
    role: str


class LoginOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
