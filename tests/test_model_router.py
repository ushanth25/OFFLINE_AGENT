import pytest
from agents.model_router import ModelRouter

def test_model_routing_capabilities():
    text_model = ModelRouter.select_model_for_capability("document")
    assert "qwen" in text_model["model_id"].lower()

    vision_model = ModelRouter.select_model_for_capability("vision")
    assert "vl" in vision_model["model_id"].lower()

    code_model = ModelRouter.select_model_for_capability("code")
    assert "coder" in code_model["model_id"].lower()

    embed_model = ModelRouter.select_model_for_capability("embedding")
    assert "embed" in embed_model["model_id"].lower()

def test_multi_stage_routing():
    stages = ModelRouter.route_execution_stages("multi_modal_inspection", ["report.pdf", "photo.jpg"], "Inspect and draft approval note")
    stage_names = [s["stage"] for s in stages]
    assert "task_understanding_and_planning" in stage_names
    assert "document_analysis" in stage_names
    assert "vision_analysis" in stage_names
    assert "knowledge_search" in stage_names
    assert "synthesis" in stage_names
    assert "docx_generation" in stage_names
    assert "verification" in stage_names
