import uuid

from pydantic import BaseModel


class PostInFeed(BaseModel):
    id: uuid.UUID
    title: str
    content: str
    # List of user ids who liked the post, matching the task's /all example shape.
    likes: list[uuid.UUID]


class UserFeed(BaseModel):
    username: str
    posts: list[PostInFeed]
