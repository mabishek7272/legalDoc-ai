from fastapi import APIRouter, Depends

from app.auth import get_telegram_user_id, verify_service_token

router = APIRouter(
    prefix="/v1",
    tags=["status"],
    dependencies=[Depends(verify_service_token)],
)


@router.get("/status")
def status(telegram_user_id: int = Depends(get_telegram_user_id)) -> dict:
    # Phase 1 stub: no background jobs exist yet (Phase 2 introduces the worker
    # job queue). This proves the auth path end-to-end for the Telegram /status
    # command without inventing job data.
    return {"active_jobs": [], "pending_approvals": []}


@router.post("/cancel")
def cancel(telegram_user_id: int = Depends(get_telegram_user_id)) -> dict:
    return {"cancelled": False, "reason": "no_active_job"}
