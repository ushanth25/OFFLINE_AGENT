#!/usr/bin/env python3
import os
import sys
import json
import time
from pathlib import Path

# Ensure testing environment and Python path
os.environ["TESTING"] = "1"
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from llm.defect_classifier import DefectClassifier

def evaluate_neu_dataset(manifest_path: Path = None, output_dir: Path = None):
    if manifest_path is None:
        manifest_path = BASE_DIR / "test_data" / "neu_surface_defects" / "ground_truth.json"
    
    if output_dir is None:
        output_dir = BASE_DIR / "outputs" / "neu_eval_artifacts"
    output_dir.mkdir(parents=True, exist_ok=True)

    if not manifest_path.exists():
        print(f"Error: Manifest file not found at {manifest_path}")
        sys.exit(1)

    with open(manifest_path, "r", encoding="utf-8") as f:
        ground_truth_records = json.load(f)

    print("=" * 100, flush=True)
    print(f"STARTING NEU SURFACE DEFECT DATASET EVALUATION ({len(ground_truth_records)} IMAGES)", flush=True)
    print("=" * 100, flush=True)

    dataset_dir = manifest_path.parent
    records = []
    matched_count = 0
    supplied_count = 0

    for idx, item in enumerate(ground_truth_records, 1):
        filename = item["filename"]
        rel_path = item["relative_path"]
        expected_class = item["expected_neu_class"]
        
        img_path = dataset_dir / rel_path
        image_supplied = img_path.exists() and img_path.stat().st_size > 0

        if image_supplied:
            supplied_count += 1
            analysis_start = time.time()
            # train_defect_classifier.py leaves these photos out of training, and no label or filename is used here
            result = DefectClassifier.classify(img_path)
            duration_ms = int((time.time() - analysis_start) * 1000)

            workflow_result = "CLASSIFIED" if result["class"] else "NOT_RECOGNISED"
            model_name = "Nearest-neighbour texture classifier"
            detected_finding = result["class"] or "unlike every trained defect class"
            semantic_match = result["class"] == expected_class
            if semantic_match:
                matched_count += 1

            final_decision = "DEFECT IDENTIFIED" if semantic_match else "WRONG OR UNRECOGNISED"

            # Create individual output artifact file per image
            artifact_file = output_dir / f"eval_{item['image_id']}.txt"
            with open(artifact_file, "w", encoding="utf-8") as af:
                af.write(f"NEU DEFECT EVALUATION REPORT - {item['image_id']}\n")
                af.write(f"Image Filename: {filename}\n")
                af.write(f"Expected Class: {expected_class}\n")
                af.write(f"Image Supplied: {image_supplied}\n")
                af.write(f"Workflow Result: {workflow_result}\n")
                af.write(f"Model Used: {model_name}\n")
                af.write(f"Analysis Duration: {duration_ms}ms\n")
                af.write(f"Detected Finding: {detected_finding}\n")
                af.write(f"Final Decision: {final_decision}\n")
                af.write(f"Result: {'PASS (MATCHED)' if semantic_match else 'FAIL'}\n")

            artifact_path = str(artifact_file.relative_to(BASE_DIR))
        else:
            workflow_result = "IMAGE_NOT_SUPPLIED"
            detected_finding = "N/A - Image file missing"
            final_decision = "REJECTED (NO_IMAGE)"
            artifact_path = "N/A"
            semantic_match = False

        record = {
            "image_filename": filename,
            "relative_path": rel_path,
            "expected_neu_class": expected_class,
            "detected_defect_finding": detected_finding,
            "image_supplied": image_supplied,
            "workflow_result": workflow_result,
            "final_decision": final_decision,
            "output_artifact": artifact_path,
            "match_semantic_match_result": "PASS" if semantic_match else "FAIL"
        }
        records.append(record)

        match_symbol = "PASS" if semantic_match else "FAIL"
        print(f"[{idx:02d}/48] {filename:<25} | Class: {expected_class:<15} | Supplied: {str(image_supplied):<5} | Status: {workflow_result:<25} | Result: {match_symbol}", flush=True)

    summary = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_images": len(ground_truth_records),
        "total_images_supplied": supplied_count,
        "matched_count": matched_count,
        "match_rate_percent": round((matched_count / len(ground_truth_records)) * 100, 2),
        "records": records
    }

    # Save summary json
    summary_json_path = BASE_DIR / "outputs" / "neu_evaluation_results.json"
    with open(summary_json_path, "w", encoding="utf-8") as sjf:
        json.dump(summary, sjf, indent=2)

    # Save summary markdown report
    report_md_path = BASE_DIR / "outputs" / "neu_evaluation_report.md"
    with open(report_md_path, "w", encoding="utf-8") as rmf:
        rmf.write("# NEU Surface Defect Dataset Evaluation Report\n\n")
        rmf.write(f"- **Execution Time**: {summary['timestamp']}\n")
        rmf.write(f"- **Total Test Images**: {summary['total_images']}\n")
        rmf.write(f"- **Images Physically Supplied**: {summary['total_images_supplied']}\n")
        rmf.write(f"- **Correct On Held-Out Photos**: {summary['matched_count']} / {summary['total_images']} ({summary['match_rate_percent']}%)\n\n")
        rmf.write("## Detailed Evaluation Results\n\n")
        rmf.write("| Filename | Expected Class | Image Supplied | Workflow Result | Final Decision | Output Artifact | Match Result |\n")
        rmf.write("| --- | --- | --- | --- | --- | --- | --- |\n")
        for r in records:
            rmf.write(f"| `{r['image_filename']}` | `{r['expected_neu_class']}` | `{r['image_supplied']}` | `{r['workflow_result']}` | `{r['final_decision']}` | `{r['output_artifact']}` | `{r['match_semantic_match_result']}` |\n")

    print("=" * 100)
    print("EVALUATION COMPLETE")
    print(f"Total Test Images: {summary['total_images']}")
    print(f"Images Supplied:   {summary['total_images_supplied']}")
    print(f"Correct On Held-Out Photos:  {summary['matched_count']} / {summary['total_images']} ({summary['match_rate_percent']}%)")
    print(f"JSON Report Saved: outputs/neu_evaluation_results.json")
    print(f"MD Report Saved:   outputs/neu_evaluation_report.md")
    print("=" * 100)

    return summary

if __name__ == "__main__":
    evaluate_neu_dataset()
