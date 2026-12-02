import uuid

from pydantic import BaseModel, EmailStr, field_validator


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr | None = None
    phone: str | None = None
    password: str

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("password must be at least 8 characters")
        return v


class LoginRequest(BaseModel):
    identifier: str
    password: str


class UserOut(BaseModel):
    id: uuid.UUID
    name: str
    email: str | None = None
    phone: str | None = None

    model_config = {"from_attributes": True}


class RegisterResponse(UserOut):
    token: str


class LoginResponse(BaseModel):
    token: str
    user: UserOut
