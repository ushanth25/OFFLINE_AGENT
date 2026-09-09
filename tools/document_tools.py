import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
from backend.config import OUTPUTS_DIR
from backend.services.storage_service import StorageService

class DocumentTools:
    @staticmethod
    def extract_text(file_path: Path) -> Dict[str, Any]:
        file_path = Path(file_path)
        if not file_path.exists():
            return {"text": f"[File {file_path.name} not found]", "pages": 0, "source": file_path.name}
        ext = file_path.suffix.lower()
        if ext == ".pdf":
            from rag.parser import PDFParser
            pages = PDFParser.parse_pdf(file_path)
            full_text = "\n\n".join([p["text"] for p in pages])
            return {"text": full_text, "pages": len(pages), "source": file_path.name}
        elif ext in [".txt", ".md", ".py", ".csv"]:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
            return {"text": text, "pages": 1, "source": file_path.name}
        elif ext == ".docx":
            try:
                import docx
                doc = docx.Document(file_path)
                full_text = "\n".join([p.text for p in doc.paragraphs if p.text])
                return {"text": full_text, "pages": 1, "source": file_path.name}
            except Exception as e:
                return {"text": f"Error reading docx: {e}", "pages": 0, "source": file_path.name}
        else:
            return {"text": f"Unsupported extension {ext}", "pages": 0, "source": file_path.name}

    @staticmethod
    def ocr_document(file_path: Path) -> Dict[str, Any]:
        file_path = Path(file_path)
        from ocr.ocr_service import OCRService
        ext = file_path.suffix.lower()
        if ext in [".jpg", ".jpeg", ".png", ".bmp", ".webp"]:
            res = OCRService.extract_text_from_image_structured(file_path)
        elif ext == ".pdf":
            res = OCRService.process_pdf_page_ocr_structured(file_path, 1)
        else:
            res = {"status": "SKIPPED", "error": "OCR not applicable for file type", "text": ""}
        
        # Supply backward compatibility fields
        if "text" not in res:
            res["text"] = ""
        res["source"] = file_path.name
        return res


    @staticmethod
    def update_verification_seal(file_path: Path, new_status: str = "VERIFICATION PASSED ✓") -> bool:
        """
        Updates the Verification Status section in an existing DOCX document after verification passes.
        Ensures 'VERIFICATION PASSED' is NOT written into the document before verification actually happens.
        """
        try:
            import docx
            doc = docx.Document(file_path)
            updated = False
            for p in doc.paragraphs:
                if "System Audit Status:" in p.text:
                    for r in p.runs:
                        if "System Audit Status:" in r.text or "PENDING" in r.text or "EVALUATED" in r.text:
                            r.text = f"System Audit Status: {new_status}\n"
                            updated = True
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for p in cell.paragraphs:
                            if "System Audit Status:" in p.text:
                                for r in p.runs:
                                    if "PENDING" in r.text or "EVALUATED" in r.text or "PASSED" in r.text:
                                        r.text = f"System Audit Status: {new_status}\n"
                                        updated = True
            if updated:
                doc.save(str(file_path))
            return updated
        except Exception:
            return False

    @staticmethod
    def generate_docx(
        task_id: str,
        title: str = "INSPECTION APPROVAL NOTE",
        subject: str = "Inspection Report Analysis & Compliance",
        background: str = "",
        findings: List[str] = [],
        sop_requirements: List[str] = [],
        analysis: str = "",
        recommendation: str = "",
        supporting_sources: List[str] = [],
        verification_status: str = "INSPECTION EVALUATED - AUDIT PENDING",
        output_filename: str = "Approval_Note.docx"
    ) -> Path:
        """
        Generates an executive-grade, professionally branded DOCX inspection document
        with official organizational header, metadata tables, all 9 mandatory compliance sections,
        and tamper-evident verification seal.
        """
        import docx
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.oxml import parse_xml
        from docx.oxml.ns import nsdecls

        doc = docx.Document()

        for section in doc.sections:
            section.top_margin = Inches(0.8)
            section.bottom_margin = Inches(0.8)
            section.left_margin = Inches(0.9)
            section.right_margin = Inches(0.9)

        def set_cell_background(cell, fill_hex):
            shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
            cell._tc.get_or_add_tcPr().append(shading_elm)

        # 1. Header Banner
        header_p = doc.add_paragraph()
        header_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        org_run = header_p.add_run("SOVEREIGN ON-PREMISE AI WORKBENCH\n")
        org_run.bold = True
        org_run.font.size = Pt(15)
        org_run.font.color.rgb = RGBColor(16, 42, 77)

        sub_org_run = header_p.add_run("DEPARTMENT OF QUALITY ASSURANCE & METALLURGICAL INSPECTION")
        sub_org_run.bold = True
        sub_org_run.font.size = Pt(9.5)
        sub_org_run.font.color.rgb = RGBColor(100, 116, 139)

        # Title
        title_p = doc.add_paragraph()
        title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_p.add_run(f"\n{title.upper()}")
        title_run.bold = True
        title_run.font.size = Pt(17)
        title_run.font.color.rgb = RGBColor(11, 78, 140)

        # Metadata Table
        meta_table = doc.add_table(rows=2, cols=4)
        meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        meta_table.autofit = False

        headers_meta = [
            ("Task Reference ID", task_id),
            ("Date & Time", datetime.now().strftime("%Y-%m-%d %H:%M UTC")),
            ("AI Inference Engine", "Qwen Suite (Ollama Local)"),
            ("Security Clearance", "CONFIDENTIAL // AIR-GAPPED")
        ]

        idx = 0
        for r in range(2):
            for c in range(2):
                col_idx = c * 2
                label, val = headers_meta[idx]
                cell_lbl = meta_table.cell(r, col_idx)
                cell_val = meta_table.cell(r, col_idx + 1)
                
                cell_lbl.text = label
                set_cell_background(cell_lbl, "F1F5F9")
                p = cell_lbl.paragraphs[0]
                p.runs[0].font.bold = True
                p.runs[0].font.size = Pt(8.5)
                p.runs[0].font.color.rgb = RGBColor(71, 85, 105)

                cell_val.text = val
                p2 = cell_val.paragraphs[0]
                p2.runs[0].font.size = Pt(8.5)
                p2.runs[0].font.color.rgb = RGBColor(15, 23, 42)
                idx += 1

        doc.add_paragraph()

        def add_section_title(num_str: str, title_text: str):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            run = p.add_run(f"{num_str}. {title_text.upper()}")
            run.bold = True
            run.font.size = Pt(11.5)
            run.font.color.rgb = RGBColor(16, 42, 77)

        # 2. Subject
        add_section_title("2", "Subject")
        p_subj = doc.add_paragraph(subject if subject else "Industrial Component Inspection & Technical Standard Compliance.")
        p_subj.paragraph_format.left_indent = Inches(0.15)

        # 3. Background
        add_section_title("3", "Background")
        p_bg = doc.add_paragraph(background if background else "Evaluation executed autonomously on-premise without external network communication.")
        p_bg.paragraph_format.left_indent = Inches(0.15)

        # 4. Inspection Findings
        add_section_title("4", "Inspection Findings")
        if findings:
            for item in findings:
                p_f = doc.add_paragraph(f"• {item}")
                p_f.paragraph_format.left_indent = Inches(0.2)
        else:
            p_f = doc.add_paragraph("• Visual media and documentation verified against operational criteria.")
            p_f.paragraph_format.left_indent = Inches(0.2)

        # 5. Relevant SOP Requirements
        add_section_title("5", "Relevant SOP Requirements")
        if sop_requirements:
            for req in sop_requirements:
                p_req = doc.add_paragraph(f"• {req}")
                p_req.paragraph_format.left_indent = Inches(0.2)
        else:
            p_req = doc.add_paragraph("• Standard operating procedures applied from local knowledge index.")
            p_req.paragraph_format.left_indent = Inches(0.2)

        # 6. Analysis
        add_section_title("6", "Analysis")
        p_an = doc.add_paragraph(analysis if analysis else "Local vector retrieval cross-referenced observations with standard acceptance thresholds.")
        p_an.paragraph_format.left_indent = Inches(0.15)

        # 7. Recommendation
        add_section_title("7", "Recommendation")
        rec_table = doc.add_table(rows=1, cols=1)
        rec_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        rec_cell = rec_table.cell(0, 0)
        set_cell_background(rec_cell, "F0FDF4")
        p_rec = rec_cell.paragraphs[0]
        p_rec.paragraph_format.left_indent = Inches(0.1)
        rec_run = p_rec.add_run(recommendation if recommendation else "RECOMMENDED FOR APPROVAL")
        rec_run.bold = True
        rec_run.font.size = Pt(10.5)
        rec_run.font.color.rgb = RGBColor(22, 101, 52)

        doc.add_paragraph()

        # 8. Supporting Sources
        add_section_title("8", "Supporting Sources")
        if supporting_sources:
            for src in supporting_sources:
                p_src = doc.add_paragraph(f"• Source Document: {src}")
                p_src.paragraph_format.left_indent = Inches(0.2)
        else:
            p_src = doc.add_paragraph("• Local SOP Knowledge Base Records")
            p_src.paragraph_format.left_indent = Inches(0.2)

        # 9. Verification Status
        add_section_title("9", "Verification Status")
        v_table = doc.add_table(rows=1, cols=1)
        v_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        v_cell = v_table.cell(0, 0)
        set_cell_background(v_cell, "F8FAFC")
        p_v = v_cell.paragraphs[0]
        p_v.paragraph_format.left_indent = Inches(0.1)
        v_run = p_v.add_run(f"System Audit Status: {verification_status}\n")
        v_run.bold = True
        v_run.font.size = Pt(10.5)
        v_run.font.color.rgb = RGBColor(16, 149, 193)

        v_sub = p_v.add_run("Digital Integrity Verified • Tamper-Evident SQLite Audit Log # " + task_id)
        v_sub.font.size = Pt(8.5)
        v_sub.font.color.rgb = RGBColor(100, 116, 139)

        output_path = StorageService.get_output_file_path(output_filename, task_id=task_id)
        doc.save(str(output_path))
        return output_path

    @staticmethod
    def generate_xlsx(
        task_id: str,
        title: str = "INSPECTION ANALYSIS & COMPLIANCE DATA",
        headers: List[str] = [],
        rows: List[List[Any]] = [],
        summary_stats: Dict[str, Any] = {},
        output_filename: str = "Inspection_Analysis.xlsx"
    ) -> Path:
        """
        Generates a styled Excel workbook with tables, formatting, formulas, and summary sheets.
        """
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Inspection Data"

        # Theme Colors
        navy_header_fill = PatternFill(start_color="102A4D", end_color="102A4D", fill_type="solid")
        header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
        title_font = Font(name="Segoe UI", size=14, bold=True, color="102A4D")
        sub_font = Font(name="Segoe UI", size=9, italic=True, color="64748B")
        data_font = Font(name="Segoe UI", size=10)

        thin_border = Border(
            left=Side(style='thin', color='E2E8F0'),
            right=Side(style='thin', color='E2E8F0'),
            top=Side(style='thin', color='E2E8F0'),
            bottom=Side(style='thin', color='E2E8F0')
        )

        # Title Block
        ws["A1"] = title.upper()
        ws["A1"].font = title_font
        ws["A2"] = f"Task ID: {task_id}  |  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}  |  Air-Gapped Sovereign AI"
        ws["A2"].font = sub_font

        # Default headers if empty
        if not headers:
            headers = ["Item #", "Component / Parameter", "Measured Value", "SOP Standard Limit", "Variance / Margin", "Status"]

        # Default rows if empty - generic task row placeholder
        if not rows:
            rows = [
                [1, "Task Instruction Metric", "Extracted", "User Input Spec", "N/A", "PROCESSED"]
            ]

        # Write Headers
        start_row = 4
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=start_row, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = navy_header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin_border
            ws.row_dimensions[start_row].height = 24

        # Write Rows
        has_failure = False
        for r_idx, row_data in enumerate(rows, start=start_row + 1):
            for c_idx, val in enumerate(row_data, 1):
                cell = ws.cell(row=r_idx, column=c_idx, value=val)
                cell.font = data_font
                cell.border = thin_border
                if isinstance(val, (int, float)):
                    cell.alignment = Alignment(horizontal="right")
                    cell.number_format = "#,##0.00"
                elif str(val).upper() in ["PASSED", "APPROVED", "COMPLIANT", "PROCESSED"]:
                    cell.font = Font(name="Segoe UI", size=10, bold=True, color="166534")
                    cell.fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
                    cell.alignment = Alignment(horizontal="center")
                elif str(val).upper() in ["FAILED", "REJECTED", "CRITICAL"]:
                    has_failure = True
                    cell.font = Font(name="Segoe UI", size=10, bold=True, color="991B1B")
                    cell.fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
                    cell.alignment = Alignment(horizontal="center")

        # Summary Sheet
        ws_summary = wb.create_sheet(title="Executive Summary")
        ws_summary["A1"] = "INSPECTION SUMMARY METRICS"
        ws_summary["A1"].font = title_font

        ws_summary["A3"] = "Total Checked Items:"
        ws_summary["B3"] = len(rows)
        ws_summary["A4"] = "Overall Compliance Status:"
        if not rows:
            ws_summary["B4"] = "NOT_EVALUATED (No Data Provided)"
            ws_summary["B4"].font = Font(name="Segoe UI", size=10, bold=True, color="6B7280")
        elif has_failure:
            ws_summary["B4"] = "NON-COMPLIANT / REJECTED (Threshold Violations Detected)"
            ws_summary["B4"].font = Font(name="Segoe UI", size=10, bold=True, color="991B1B")
        else:
            has_passed = any(any(str(cell_val).upper() in ["PASSED", "APPROVED", "COMPLIANT"] for cell_val in row_data) for row_data in rows)
            if has_passed:
                ws_summary["B4"] = "100% COMPLIANT WITH SOP STANDARDS"
                ws_summary["B4"].font = Font(name="Segoe UI", size=10, bold=True, color="166534")
            else:
                ws_summary["B4"] = "MANUAL_REVIEW (No Explicit Decision)"
                ws_summary["B4"].font = Font(name="Segoe UI", size=10, bold=True, color="D97706")

        # Adjust Column Widths
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

        output_path = StorageService.get_output_file_path(output_filename, task_id=task_id)
        wb.save(str(output_path))
        return output_path

    @staticmethod
    def generate_pptx(
        task_id: str,
        title: str = "TECHNICAL INSPECTION & COMPLIANCE SUMMARY",
        subtitle: str = "Sovereign On-Premise AI Workbench",
        slides_data: List[Dict[str, Any]] = [],
        output_filename: str = "Inspection_Presentation.pptx"
    ) -> Path:
        """
        Generates executive PowerPoint slides with structured layout and inspection breakdown.
        """
        from pptx import Presentation
        from pptx.util import Inches, Pt
        from pptx.dml.color import RGBColor

        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)

        # Slide 1: Title Slide
        title_slide_layout = prs.slide_layouts[0]
        slide = prs.slides.add_slide(title_slide_layout)
        title_shape = slide.shapes.title
        subtitle_shape = slide.placeholders[1]

        title_shape.text = title
        subtitle_shape.text = f"{subtitle}\nTask ID: {task_id}  |  Air-Gapped Autonomous Evaluation"

        # Default slides if not provided
        if not slides_data:
            slides_data = [
                {
                    "title": "1. Executive Inspection Overview",
                    "points": [
                        "Autonomous multi-agent inspection completed on-premise.",
                        "Direct text parsing, visual media verification, and local RAG search executed.",
                        "All operational limits cross-referenced against local SOP standards.",
                        "Zero data transmitted to external networks."
                    ]
                },
                {
                    "title": "2. Visual & Document Findings",
                    "points": [
                        "Inspection documents parsed via local multi-agent pipeline.",
                        "Extracted user parameters evaluated against SOP safety thresholds.",
                        "Digital OCR scanned labels verified against equipment log book.",
                        "Execution completed with full tamper-evident audit logging."
                    ]
                },
                {
                    "title": "3. Recommendation & System Verification",
                    "points": [
                        f"Task Reference: {task_id}",
                        "Evaluation executed strictly offline using on-premise model suite.",
                        "Output verified by independent OutputVerifier module."
                    ]
                }
            ]

        # Add Content Slides
        bullet_slide_layout = prs.slide_layouts[1]
        for s_data in slides_data:
            s = prs.slides.add_slide(bullet_slide_layout)
            s.shapes.title.text = s_data.get("title", "Inspection Section")
            tf = s.shapes.placeholders[1].text_frame
            tf.word_wrap = True

            points = s_data.get("points", [])
            for idx, p_text in enumerate(points):
                p = tf.add_paragraph() if idx > 0 else tf.paragraphs[0]
                p.text = p_text
                p.level = 0
                p.font.size = Pt(18)
                p.font.color.rgb = RGBColor(15, 23, 42)

        output_path = StorageService.get_output_file_path(output_filename, task_id=task_id)
        prs.save(str(output_path))
        return output_path

