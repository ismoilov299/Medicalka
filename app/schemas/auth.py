from pydantic import BaseModel, EmailStr

from app.schemas.user import UserRead


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RegisterResponse(BaseModel):
    user: UserRead
    # There is no real SMTP in this task, so the verification token is returned directly
    # to keep the verification flow demonstrable/testable.
    verification_token: str


class VerificationTokenResponse(BaseModel):
    verification_token: str


class MessageResponse(BaseModel):
    detail: str
