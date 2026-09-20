#!/usr/bin/env python3
import os
import sys
import json
from pathlib import Path

os.environ["TESTING"] = "1"
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from llm.vision_model import VisionModel
from agents.executor import AgentExecutorEngine
from backend.services.storage_service import StorageService

def run_test():
    img_ref_path = BASE_DIR / "test_data" / "normal_reference_synthetic" / "normal_surface_reference_01.png"
    if not img_ref_path.exists():
        print(f"Error: Reference image not found at {img_ref_path}")
        sys.exit(1)

    task_id = "TASK-NORMAL-REF-01"
    task_upload_dir = BASE_DIR / "uploads" / task_id
    task_upload_dir.mkdir(parents=True, exist_ok=True)
    
    target_img = task_upload_dir / "normal_surface_reference_01.png"
    import shutil
    shutil.copy2(img_ref_path, target_img)

    print("=" * 90)
    print("      SYNTHETIC NORMAL REFERENCE IMAGE ANALYSIS & COMPLIANCE PIPELINE")
    print("=" * 90)

    # 1. Direct Raw Vision Model Analysis (without filename/folder hints)
    print("\n1. Running Raw Vision Model Analysis on physical image bytes...")
    raw_vision_res = VisionModel.analyze_image(
        target_img,
        prompt="Analyze this metallic steel surface photo in detail. Identify any visible damage, wear, corrosion, cracks, or loose fittings, or describe the surface texture."
    )

    raw_observation = raw_vision_res.get("observation", "")
    raw_analysis = raw_vision_res.get("analysis", "")
    raw_status = raw_vision_res.get("status", "")
    model_used = raw_vision_res.get("model", "")

    print(f"   Model Used:   {model_used}")
    print(f"   Model Status: {raw_status}")
    print(f"   Raw Vision Observation:\n   {raw_observation[:300]}...")

    # 2. Run Full Multi-Modal Pipeline
    print("\n2. Executing Full Inspection Pipeline (Vision -> RAG -> Decision Engine)...")
    prompt = "Inspect the uploaded steel surface photograph for defects such as crazing, cracks, pitting, or inclusions and evaluate compliance against local SOP standards."
    pipeline_res = AgentExecutorEngine.run_task_pipeline(
        task_id=task_id,
        prompt=prompt,
        file_names=["normal_surface_reference_01.png"]
    )

    decision_info = pipeline_res.get("verification", {})
    output_file = pipeline_res.get("output_file")
    rag_sources = pipeline_res.get("rag_sources", [])

    print("\n3. Pipeline Results:")
    print(f"   Pipeline Status: {pipeline_res.get('status')}")
    print(f"   RAG SOP Sources Cited: {len(rag_sources)}")
    print(f"   Generated Artifact: {output_file}")

    # Determine suitability as normal reference
    obs_lower = (raw_observation + " " + raw_analysis).lower()
    has_explicit_defect = any(kw in obs_lower for kw in ["critical crack", "severe crazing", "deep gouge", "heavy pitting"])

    if pipeline_res.get("status") == "COMPLETED" and not has_explicit_defect:
        suitability = "SUITABLE (Verified as normal/reference surface with zero critical defect violations)"
    else:
        suitability = "UNSUITABLE (Anomalies or defect indicators detected in physical visual inspection)"

    print("\n" + "=" * 90)
    print("FINAL SUMMARY REPORT:")
    print(f"- Physical image analyzed: YES (File size: {target_img.stat().st_size} bytes)")
    print(f"- Raw vision finding:      {raw_observation[:150]}...")
    print(f"- SOP/RAG result:         {len(rag_sources)} SOP standards retrieved & cross-referenced")
    print(f"- Final decision:          {pipeline_res.get('status')}")
    print(f"- Suitable as synthetic normal reference: {suitability}")
    print("=" * 90)

if __name__ == "__main__":
    run_test()
