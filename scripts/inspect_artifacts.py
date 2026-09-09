import sys
import os
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from backend.config import OUTPUTS_DIR
import docx
import openpyxl
from pptx import Presentation

def inspect_all_artifacts():
    print("=" * 80)
    print("READING ACTUAL GENERATED ARTIFACT CONTENTS FOR TEST A AND TEST B")
    print("=" * 80)

    files_map = {
        "DOCX TEST A": OUTPUTS_DIR / "TEST-A-NORMAL" / "Approval_Note_TEST-A-NORMAL.docx",
        "DOCX TEST B": OUTPUTS_DIR / "TEST-B-DEFECT" / "Approval_Note_TEST-B-DEFECT.docx",
        "XLSX TEST A": OUTPUTS_DIR / "TEST-A-NORMAL-XLSX" / "Inspection_Analysis_TEST-A-NORMAL-XLSX.xlsx",
        "XLSX TEST B": OUTPUTS_DIR / "TEST-B-DEFECT-XLSX" / "Inspection_Analysis_TEST-B-DEFECT-XLSX.xlsx",
        "PPTX TEST A": OUTPUTS_DIR / "TEST-A-NORMAL-PPTX" / "Inspection_Presentation_TEST-A-NORMAL-PPTX.pptx",
        "PPTX TEST B": OUTPUTS_DIR / "TEST-B-DEFECT-PPTX" / "Inspection_Presentation_TEST-B-DEFECT-PPTX.pptx",
    }

    for label, fp in files_map.items():
        print(f"\n{"="*40}")
        print(f"ARTIFACT: {label} ({fp})")
        print(f"{"="*40}")
        
        if not fp.exists():
            # rglob fallback
            matches = list(OUTPUTS_DIR.rglob(fp.name))
            if matches:
                fp = matches[0]

        ext = fp.suffix.lower()
        if ext == ".docx":
            doc = docx.Document(fp)
            p_text = "\n".join([p.text for p in doc.paragraphs if p.text])
            tbl_text = "\n".join([cell.text for t in doc.tables for r in t.rows for cell in r.cells if cell.text])
            full_text = p_text + "\n" + tbl_text
            print("FULL EXTRACTED DOCX TEXT:\n")
            print(full_text)
            
        elif ext == ".xlsx":
            wb = openpyxl.load_workbook(fp)
            ws_data = wb["Inspection Data"]
            print("SHEET 'Inspection Data' ROWS:")
            for r in range(1, ws_data.max_row + 1):
                row_vals = [ws_data.cell(r, c).value for c in range(1, ws_data.max_column + 1)]
                if any(v is not None for v in row_vals):
                    print(f"Row {r}: {row_vals}")
            
            ws_sum = wb["Executive Summary"]
            print("\nSHEET 'Executive Summary' ROWS:")
            for r in range(1, ws_sum.max_row + 1):
                row_vals = [ws_sum.cell(r, c).value for c in range(1, ws_sum.max_column + 1)]
                if any(v is not None for v in row_vals):
                    print(f"Row {r}: {row_vals}")

        elif ext == ".pptx":
            prs = Presentation(fp)
            print(f"TOTAL SLIDES: {len(prs.slides)}")
            for idx, slide in enumerate(prs.slides, 1):
                slide_text = "\n".join([shape.text for shape in slide.shapes if shape.has_text_frame])
                print(f"\n--- SLIDE {idx} ---")
                print(slide_text)

if __name__ == "__main__":
    inspect_all_artifacts()
