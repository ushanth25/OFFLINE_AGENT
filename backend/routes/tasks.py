from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional
from backend.models import TaskRequest, TaskStatusResponse
from agents.task_router import TaskRouter
from agents.planner import AgentPlanner
from agents.executor import AgentExecutorEngine
from backend.services.audit_service import AuditService
from backend.services.storage_service import StorageService

router = APIRouter()

active_tasks: Dict[str, Dict[str, Any]] = {}

@router.post("/tasks")
@router.post("/api/tasks")
def create_task(req: TaskRequest):
    routing = TaskRouter.route_task(req.prompt, req.file_names, workflow_type=req.workflow_type)
    plan = AgentPlanner.create_plan(req.prompt, routing)

    task_data = {
        "task_id": req.task_id,
        "status": "PENDING",
        "prompt": req.prompt,
        "uploaded_files": req.file_names,
        "workflow_type": req.workflow_type,
        "routing": routing,
        "plan": plan,
        "rag_sources": [],
        "output_file": None,
        "verification": None,
        "errors": []
    }
    active_tasks[req.task_id] = task_data
    return task_data

@router.post("/tasks/{task_id}/run")
@router.post("/api/tasks/{task_id}/run")
def run_task(task_id: str, req: Optional[TaskRequest] = None):
    try:
        workflow_type = None
        if task_id in active_tasks:
            prompt = active_tasks[task_id]["prompt"]
            file_names = active_tasks[task_id]["uploaded_files"]
            workflow_type = active_tasks[task_id].get("workflow_type")
        elif req:
            prompt = req.prompt
            file_names = req.file_names
            workflow_type = req.workflow_type
        else:
            log = AuditService.get_task_log(task_id)
            if log:
                prompt = log["user_request"]
                file_names = log["uploaded_files"]
            else:
                raise HTTPException(status_code=404, detail=f"Task {task_id} not found.")

        result = AgentExecutorEngine.run_task_pipeline(task_id, prompt, file_names, workflow_type=workflow_type)
        active_tasks[task_id] = result
        return result
    except HTTPException:
        raise
    except Exception as e:
        err_res = {
            "task_id": task_id,
            "status": "FAILED",
            "errors": [str(e)],
            "execution_logs": [{"timestamp": "", "component": "ERROR", "message": f"Pipeline execution failed: {str(e)}"}]
        }
        active_tasks[task_id] = err_res
        return err_res

@router.get("/tasks/{task_id}")
@router.get("/api/tasks/{task_id}")
def get_task_status(task_id: str):
    if task_id in active_tasks:
        return active_tasks[task_id]
    
    log = AuditService.get_task_log(task_id)
    if log:
        return {
            "task_id": log["task_id"],
            "status": "COMPLETED" if not log.get("errors") else "FAILED",
            "prompt": log["user_request"],
            "uploaded_files": log["uploaded_files"],
            "routing": {
                "task_type": "document_analysis",
                "selected_agent": log["selected_agent"],
                "selected_model": log["selected_model"],
                "reason": log["routing_reason"]
            },
            "plan": {"goal": log["user_request"], "steps": log["execution_steps"]},
            "rag_sources": log["rag_sources"],
            "output_file": log["generated_files"][0] if log.get("generated_files") else None,
            "verification": log["verification_result"],
            "errors": log["errors"]
        }

    raise HTTPException(status_code=404, detail=f"Task {task_id} not found.")
