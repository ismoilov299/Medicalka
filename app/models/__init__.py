"""SQLAlchemy models.

Importing every model here guarantees that all mappers and relationships are registered
before the first query and before Alembic/metadata introspection.
"""

from app.models.comment import Comment
from app.models.like import Like
from app.models.post import Post
from app.models.user import User
from app.models.verification import EmailVerificationToken

__all__ = ["Comment", "EmailVerificationToken", "Like", "Post", "User"]
