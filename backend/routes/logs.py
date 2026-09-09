from fastapi import APIRouter, HTTPException
from backend.services.audit_service import AuditService

router = APIRouter()

@router.get("/logs/errors")
def list_error_logs(limit: int = 50):
    return AuditService.get_error_logs(limit=limit)

@router.get("/logs/{task_id}")
def get_task_audit_log(task_id: str):
    log = AuditService.get_task_log(task_id)
    if not log:
        raise HTTPException(status_code=404, detail=f"Audit log for task '{task_id}' was not found.")
    return log

@router.get("/logs")
def list_audit_logs():
    return AuditService.list_all_logs()

