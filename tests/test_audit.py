from backend.services.audit_service import AuditService

def test_audit_database():
    AuditService.init_db()
    task_id = "TASK-AUDIT-UNIT-TEST"
    AuditService.save_task_log({
        "task_id": task_id,
        "user_request": "Audit test prompt",
        "uploaded_files": ["test.pdf"],
        "selected_agent": "Document Agent",
        "selected_model": "Qwen 3 8B",
        "routing_reason": "Unit test",
        "execution_steps": [],
        "rag_sources": [],
        "tools_called": ["extract_text"],
        "generated_files": ["Approval_Note.docx"],
        "verification_result": {"status": "passed"},
        "errors": []
    })

    log = AuditService.get_task_log(task_id)
    assert log is not None
    assert log["task_id"] == task_id
    assert log["selected_agent"] == "Document Agent"
