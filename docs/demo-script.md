# SIH Demonstration Script

## Demo Overview
Demonstrates the full end-to-end sovereign workflow using sample files:
- `inspection_report.pdf`
- `inspection_photo.jpg`

## Step-by-Step Demo Flow

1. **Start System Backend**:
   ```bash
   python backend/main.py
   ```

2. **Open API Interactive Playground**:
   Navigate to `http://localhost:8000/docs`.

3. **Upload Demonstration Files**:
   Execute `POST /upload` with `inspection_report.pdf` and `inspection_photo.jpg`.
   Notice unique Task ID generated (e.g. `TASK-2026-0001`).

4. **Trigger Agent Task**:
   Execute `POST /tasks/{task_id}/run` with Prompt:
   *"Analyze this inspection report and inspection image using the available SOPs and manuals. Determine the relevant findings and prepare an approval note."*

5. **Observe Automatic Routing**:
   - `Task Type`: `multi_modal_inspection`
   - `Selected Agent`: `Document Agent + Vision Agent`
   - `Selected Model`: `Local Text Model + Local Vision Model`

6. **Observe Live Step-by-Step Execution**:
   Step 1 through Step 10 completes with status `COMPLETED`.

7. **Review Retrieved RAG Sources**:
   - `inspection_sop.pdf` (Page 1, Relevance 91%)
   - `maintenance_manual.pdf` (Page 1, Relevance 86%)

8. **Review Verification Result**:
   - Status: `VERIFICATION PASSED ✓`
   - Checks: File exists, approved directory, DOCX readable, required 9 sections present, sources cited.

9. **Open Downloaded Approval Note**:
   Execute `GET /outputs/Approval_Note.docx` to open real DOCX document.

10. **Test Offline Proof**:
    Disable Wi-Fi / Ethernet on host machine. Re-run task pipeline. Confirm 100% operational success with 0 external calls.
