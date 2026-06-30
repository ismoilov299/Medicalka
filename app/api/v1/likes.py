import uuid

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.services.like import LikeService, get_like_service

router = APIRouter(prefix="/posts", tags=["likes"])


# Liking is allowed for any authenticated user, including unverified ones (§1.4).
@router.post(
    "/{post_id}/like",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def like_post(
    post_id: uuid.UUID,
    user: User = Depends(get_current_user),
    service: LikeService = Depends(get_like_service),
) -> MessageResponse:
    await service.like_post(user.id, post_id)
    return MessageResponse(detail="Post liked")


@router.delete("/{post_id}/like", status_code=status.HTTP_204_NO_CONTENT)
async def unlike_post(
    post_id: uuid.UUID,
    user: User = Depends(get_current_user),
    service: LikeService = Depends(get_like_service),
) -> None:
    await service.unlike_post(user.id, post_id)
