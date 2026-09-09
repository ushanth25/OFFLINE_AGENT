import pytest
from agents.task_router import TaskRouter

def test_task_router_classification():
    # Document Task
    r1 = TaskRouter.route_task("Summarize this inspection report", ["inspection_report.pdf"])
    assert "Document Agent" in r1["selected_agent"]
    assert r1["task_type"] == "document_analysis"

    # Vision Task
    r2 = TaskRouter.route_task("Analyze this image and identify the visible defect", ["defect.jpg"])
    assert "Vision Agent" in r2["selected_agent"]
    assert r2["task_type"] == "vision_analysis"

    # Coding Task
    r3 = TaskRouter.route_task("Find and fix the error in this Python code", ["script.py"])
    assert "Coding Agent" in r3["selected_agent"]
    assert r3["task_type"] == "coding_task"

    # Combined Multi-modal Task
    r4 = TaskRouter.route_task("Analyze this PDF and image together and create an approval report", ["doc.pdf", "photo.png"])
    assert "Document Agent" in r4["selected_agent"]
    assert "Vision Agent" in r4["selected_agent"]
    assert r4["task_type"] == "multi_modal_inspection"
