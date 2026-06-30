import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import Pagination, get_current_verified_user, pagination_params
from app.models.user import User
from app.schemas.common import Page
from app.schemas.post import PostCreate, PostDetail, PostRead, PostUpdate
from app.services.post import PostService, get_post_service

router = APIRouter(prefix="/posts", tags=["posts"])


@router.get("", response_model=Page[PostRead])
async def list_posts(
    pagination: Pagination = Depends(pagination_params),
    q: str | None = Query(None, description="Search term matched against title/content"),
    date_from: datetime | None = Query(None, description="Filter: created_at >= date_from"),
    date_to: datetime | None = Query(None, description="Filter: created_at <= date_to"),
    service: PostService = Depends(get_post_service),
) -> Page[PostRead]:
    return await service.list_posts(
        limit=pagination.limit,
        offset=pagination.offset,
        search=q,
        date_from=date_from,
        date_to=date_to,
    )


@router.post("", response_model=PostRead, status_code=status.HTTP_201_CREATED)
async def create_post(
    data: PostCreate,
    user: User = Depends(get_current_verified_user),
    service: PostService = Depends(get_post_service),
) -> PostRead:
    return await service.create_post(user.id, data)


@router.get("/{post_id}", response_model=PostDetail)
async def get_post(
    post_id: uuid.UUID,
    service: PostService = Depends(get_post_service),
) -> PostDetail:
    return await service.get_post(post_id)


@router.patch("/{post_id}", response_model=PostRead)
async def update_post(
    post_id: uuid.UUID,
    data: PostUpdate,
    user: User = Depends(get_current_verified_user),
    service: PostService = Depends(get_post_service),
) -> PostRead:
    return await service.update_post(user.id, post_id, data)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: uuid.UUID,
    user: User = Depends(get_current_verified_user),
    service: PostService = Depends(get_post_service),
) -> None:
    await service.delete_post(user.id, post_id)
