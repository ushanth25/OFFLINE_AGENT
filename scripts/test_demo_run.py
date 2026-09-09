import requests
import json
from pathlib import Path

BASE_URL = "http://localhost:8000"
DEMO_DIR = Path(__file__).resolve().parent.parent / "demo_files"

def run_demo():
    print("=== 1. Uploading Files ===")
    report_file = DEMO_DIR / "inspection_report.pdf"
    photo_file = DEMO_DIR / "inspection_photo.jpg"

    files = [
        ("files", (report_file.name, open(report_file, "rb"), "application/pdf")),
        ("files", (photo_file.name, open(photo_file, "rb"), "image/jpeg")),
    ]

    up_res = requests.post(f"{BASE_URL}/upload", files=files)
    up_data = up_res.json()
    print("Upload Response:", json.dumps(up_data, indent=2))

    task_id = up_data["task_id"]
    file_names = up_data["uploaded_files"]

    print("\n=== 2. Creating Task & Routing ===")
    prompt = "Analyze this inspection report and inspection image using the available SOPs and manuals. Determine the relevant findings and prepare an approval note."
    
    task_payload = {
        "task_id": task_id,
        "prompt": prompt,
        "file_names": file_names
    }

    task_res = requests.post(f"{BASE_URL}/tasks", json=task_payload)
    task_data = task_res.json()
    print("Routing Response:", json.dumps(task_data["routing"], indent=2))

    print("\n=== 3. Executing Agent Pipeline ===")
    run_res = requests.post(f"{BASE_URL}/tasks/{task_id}/run")
    run_data = run_res.json()
    
    print("Status:", run_data.get("status"))
    print("Generated DOCX:", run_data.get("output_file"))
    print("Verification Result:", json.dumps(run_data.get("verification"), indent=2))

    print("\n=== 4. Fetching Audit Log ===")
    log_res = requests.get(f"{BASE_URL}/logs/{task_id}")
    log_data = log_res.json()
    print("Audit Log Summary:")
    print("- Task ID:", log_data["task_id"])
    print("- Selected Agent:", log_data["selected_agent"])
    print("- Selected Model:", log_data["selected_model"])
    print("- Tools Called:", log_data["tools_called"])
    print("- RAG Sources Retrieved:", len(log_data["rag_sources"]))

    print("\n=== 5. Fetching Offline Status ===")
    off_res = requests.get(f"{BASE_URL}/offline/status")
    print("Offline Status:", json.dumps(off_res.json(), indent=2))

if __name__ == "__main__":
    run_demo()
