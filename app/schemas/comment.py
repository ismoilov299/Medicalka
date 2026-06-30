import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.common import CommentContent
from app.schemas.user import AuthorRead


class CommentCreate(BaseModel):
    content: CommentContent


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    post_id: uuid.UUID
    author: AuthorRead
    content: str
    created_at: datetime
