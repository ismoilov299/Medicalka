import uuid

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_verified_user
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentRead
from app.services.comment import CommentService, get_comment_service

router = APIRouter(prefix="/posts", tags=["comments"])


@router.get("/{post_id}/comments", response_model=list[CommentRead])
async def list_comments(
    post_id: uuid.UUID,
    service: CommentService = Depends(get_comment_service),
) -> list[CommentRead]:
    return await service.list_for_post(post_id)


@router.post(
    "/{post_id}/comments",
    response_model=CommentRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_comment(
    post_id: uuid.UUID,
    data: CommentCreate,
    user: User = Depends(get_current_verified_user),
    service: CommentService = Depends(get_comment_service),
) -> CommentRead:
    return await service.add_comment(user, post_id, data)


@router.delete(
    "/{post_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_comment(
    post_id: uuid.UUID,
    comment_id: uuid.UUID,
    user: User = Depends(get_current_verified_user),
    service: CommentService = Depends(get_comment_service),
) -> None:
    await service.delete_comment(user.id, post_id, comment_id)
