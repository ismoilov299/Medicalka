from fastapi import APIRouter, Depends

from app.api.deps import Pagination, pagination_params
from app.schemas.common import Page
from app.schemas.feed import UserFeed
from app.services.feed import FeedService, get_feed_service

router = APIRouter(tags=["feed"])


@router.get("/feed", response_model=Page[UserFeed])
@router.get("/all", response_model=Page[UserFeed], include_in_schema=False)
async def get_feed(
    pagination: Pagination = Depends(pagination_params),
    service: FeedService = Depends(get_feed_service),
) -> Page[UserFeed]:
    """Users with their posts and the user-ids who liked each post (paginated by user)."""
    return await service.get_feed(limit=pagination.limit, offset=pagination.offset)
