from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.tasks.cleanup import cleanup_unverified_users

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


@router.post("/cleanup-unverified")
async def trigger_cleanup_unverified() -> dict[str, str]:
    """Enqueue cleanup on the broker; it runs in the Celery worker, not inline (§1.11)."""
    task = cleanup_unverified_users.delay()
    return {"task_id": task.id, "status": "queued"}
