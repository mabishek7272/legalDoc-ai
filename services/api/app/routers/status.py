from fastapi import APIRouter, Depends

from app.auth import require_allowed_user, verify_service_token
from app.models import User

router = APIRouter(
    prefix="/v1",
    tags=["status"],
    dependencies=[Depends(verify_service_token)],
)


@router.get("/status")
def status(user: User = Depends(require_allowed_user)) -> dict:
    # Phase 1 stub: no background jobs exist yet (Phase 2 introduces the worker
    # job queue). This proves the auth path end-to-end for the Telegram /status
    # command without inventing job data.
    return {"active_jobs": [], "pending_approvals": []}


@router.post("/cancel")
def cancel(user: User = Depends(require_allowed_user)) -> dict:
    return {"cancelled": False, "reason": "no_active_job"}
