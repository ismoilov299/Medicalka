import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.schemas.common import FullName, Password, Username


class UserCreate(BaseModel):
    email: EmailStr
    username: Username
    full_name: FullName
    password: Password


class UserUpdate(BaseModel):
    username: Username | None = None
    full_name: FullName | None = None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    username: str
    full_name: str
    is_verified: bool
    created_at: datetime
    updated_at: datetime


class AuthorRead(BaseModel):
    """Compact public author representation embedded in posts/comments."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    full_name: str
