import pytest
import os
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def test_neu_ground_truth_manifest_exists():
    manifest_path = BASE_DIR / "test_data" / "neu_surface_defects" / "ground_truth.json"
    assert manifest_path.exists(), "Ground truth manifest ground_truth.json must exist in test_data/neu_surface_defects/"
    
    with open(manifest_path, "r", encoding="utf-8") as f:
        records = json.load(f)
    
    assert len(records) == 48, f"Expected 48 ground truth records, got {len(records)}"
    
    classes = set(r["expected_neu_class"] for r in records)
    expected_classes = {"crazing", "pitted_surface", "scratches", "inclusion", "patches", "rolled_in_scale"}
    assert classes == expected_classes, f"Mismatch in expected classes: {classes} vs {expected_classes}"

def test_neu_dataset_image_files_exist():
    dataset_dir = BASE_DIR / "test_data" / "neu_surface_defects"
    classes = ["crazing", "pitted_surface", "scratches", "inclusion", "patches", "rolled_in_scale"]
    
    total_images = 0
    for cls_name in classes:
        cls_dir = dataset_dir / cls_name
        assert cls_dir.exists() and cls_dir.is_dir(), f"Class directory missing: {cls_dir}"
        jpgs = list(cls_dir.glob("*.jpg"))
        assert len(jpgs) >= 8, f"Expected at least 8 images in {cls_name}, got {len(jpgs)}"
        total_images += len(jpgs)
        
    assert total_images >= 48, f"Expected at least 48 total images, found {total_images}"

def test_neu_dataset_evaluation_runner():
    from scripts.evaluate_neu_dataset import evaluate_neu_dataset
    
    summary = evaluate_neu_dataset()
    assert summary["total_images"] == 48
    assert summary["total_images_supplied"] == 48
    # Measured 48/48 on photos kept out of training, leave a little room for library changes
    assert summary["matched_count"] >= 45
    assert len(summary["records"]) == 48
    
    # Check structure of records
    first_record = summary["records"][0]
    required_keys = [
        "image_filename", "expected_neu_class", "detected_defect_finding",
        "image_supplied", "workflow_result", "final_decision",
        "output_artifact", "match_semantic_match_result"
    ]
    for k in required_keys:
        assert k in first_record, f"Missing required key '{k}' in evaluation record"
