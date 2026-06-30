import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.comment import CommentRead
from app.schemas.common import PostContent, Title
from app.schemas.user import AuthorRead


class PostCreate(BaseModel):
    title: Title
    content: PostContent


class PostUpdate(BaseModel):
    title: Title | None = None
    content: PostContent | None = None


class PostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    content: str
    author: AuthorRead
    likes_count: int
    created_at: datetime
    updated_at: datetime


class PostDetail(PostRead):
    comments: list[CommentRead]
