import os
import sys
from typing import List
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.config import DOCUMENTS_DIR, BASE_DIR

def create_pdf(path: Path, title: str, content: List[str]):
    try:
        import pymupdf
        doc = pymupdf.open()
        page = doc.new_page()
        text = f"{title}\n\n" + "\n".join(content)
        page.insert_text((50, 50), text, fontsize=11)
        doc.save(str(path))
        doc.close()
    except Exception as e:
        import pymupdf
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((50, 50), title, fontsize=11)
        doc.save(str(path))
        doc.close()

def create_sample_image(path: Path):
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new('RGB', (600, 400), color=(240, 240, 240))
        d = ImageDraw.Draw(img)
        d.rectangle([50, 50, 550, 350], outline=(0, 51, 102), width=4)
        d.text((70, 70), "INSPECTION PHOTO: COMPONENT A-102", fill=(0, 0, 0))
        d.text((70, 100), "Visual Status: Operational Wear Normal", fill=(0, 128, 0))
        d.text((70, 130), "Pressure Gauge: 4.2 Bar (Within limits)", fill=(0, 0, 128))
        d.text((70, 160), "Serial: SN-2026-X99", fill=(100, 100, 100))
        img.save(str(path))
    except Exception as e:
        pass

def seed_demo_environment():
    print("=== Seeding Demo SOP Documents & Inspection Inputs ===")
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. inspection_sop.pdf
    create_pdf(
        DOCUMENTS_DIR / "inspection_sop.pdf",
        "STANDARD OPERATING PROCEDURE: EQUIPMENT INSPECTION (SOP-INS-2026)",
        [
            "1. PURPOSE & SCOPE",
            "This procedure defines mandatory inspection criteria for industrial pressure vessels and mechanical pumps.",
            "2. INSPECTION THRESHOLDS & REQUIREMENTS",
            "Requirement 1: Operating pressure must remain between 3.5 Bar and 5.0 Bar during routine operational testing.",
            "Requirement 2: Surface corrosion or physical defects must not exceed 0.5mm depth on critical load surfaces.",
            "Requirement 3: Vibration levels shall not exceed 2.8 mm/s RMS under full operational speed.",
            "Requirement 4: Every inspection report must be cross-verified against SOP-INS-2026 and approved prior to clearance.",
            "3. VERIFICATION & APPROVAL",
            "An approval note must detail findings, cite page numbers from applicable manuals, and verify compliance."
        ]
    )

    # 2. maintenance_manual.pdf
    create_pdf(
        DOCUMENTS_DIR / "maintenance_manual.pdf",
        "MAINTENANCE & OPERATION MANUAL (MAN-MAINT-102)",
        [
            "CHAPTER 4: ROUTINE PUMP & VALVE MAINTENANCE",
            "Page 12: Hydraulic seal inspection must be performed every 500 operating hours.",
            "If operating pressure deviates by more than 15% from 4.0 Bar baseline, execute seal replacement protocol.",
            "Inspect bearing assembly for unusual acoustic resonance or temperature rise exceeding 65 deg C."
        ]
    )

    # 3. safety_manual.pdf
    create_pdf(
        DOCUMENTS_DIR / "safety_manual.pdf",
        "PLANT SAFETY & COMPLIANCE MANUAL (MAN-SAFE-001)",
        [
            "SECTION 8: EMERGENCY SHUTDOWN AND AUDIT PROTOCOLS",
            "Safety Protocol 8.1: Unverified or uninspected machinery must be tagged OUT OF SERVICE immediately.",
            "Safety Protocol 8.2: All inspection approval notes must be stored in secure audit log records with digital verification."
        ]
    )

    # 4. Ingest knowledge base
    from rag.ingestion import DocumentIngestionPipeline
    pipeline = DocumentIngestionPipeline()
    res = pipeline.ingest_directory()
    print(f"Ingested {res['processed_files']} SOP files ({res['total_chunks']} chunks) into local FAISS vector store.")

    # 5. Create sample user upload files in workspace root for easy demo testing
    demo_files_dir = BASE_DIR / "demo_files"
    demo_files_dir.mkdir(parents=True, exist_ok=True)

    create_pdf(
        demo_files_dir / "inspection_report.pdf",
        "FIELD INSPECTION REPORT - COMPONENT A-102",
        [
            "Report ID: REP-2026-088",
            "Inspector: Senior Engineer",
            "Component ID: Pump Assembly A-102",
            "Inspection Date: August 26, 2026",
            "Observed Operating Pressure: 4.2 Bar",
            "Vibration Level: 2.1 mm/s RMS",
            "Visual Status: Minor surface wear noted on exterior housing; seal integrity intact; zero fluid leak.",
            "Summary: Equipment functioning within standard baseline tolerances. Recommended for approval note preparation."
        ]
    )

    create_sample_image(demo_files_dir / "inspection_photo.jpg")
    print(f"Created demo input files in: {demo_files_dir}")

if __name__ == "__main__":
    from typing import List
    seed_demo_environment()
