"""Shared schema building blocks: reusable validated field types and a generic page.

Centralising the field constraints (§1.7 of the task) here keeps validation rules in one
place and reusable across create/update schemas.
"""

import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, StringConstraints

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")
# 2-100 chars, must start and end with a letter (latin/cyrillic); inner spaces/hyphens ok.
_FULL_NAME_RE = re.compile(r"^[A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё \-]{0,98}[A-Za-zА-Яа-яЁё]$")


def _validate_username(value: str) -> str:
    if not _USERNAME_RE.match(value):
        raise ValueError("username must be 3-32 characters: latin letters, digits, or underscore")
    return value


def _validate_full_name(value: str) -> str:
    value = value.strip()
    if not _FULL_NAME_RE.match(value):
        raise ValueError("full_name must be 2-100 characters: letters, spaces, or hyphens")
    return value


Username = Annotated[str, AfterValidator(_validate_username)]
FullName = Annotated[str, AfterValidator(_validate_full_name)]
Title = Annotated[str, StringConstraints(min_length=5, max_length=255)]
PostContent = Annotated[str, StringConstraints(min_length=1, max_length=10_000)]
CommentContent = Annotated[str, StringConstraints(min_length=1, max_length=2_000)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class Page[T](BaseModel):
    """Generic paginated envelope used by list endpoints."""

    items: list[T]
    total: int
    limit: int
    offset: int
