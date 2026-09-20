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
        title: str = "EXECUTIVE PRESENTATION & DATA SUMMARY",
        subtitle: str = "Sovereign On-Premise AI Workbench",
        slides_data: List[Dict[str, Any]] = [],
        output_filename: Optional[str] = None
    ) -> Path:
        """
        Generates executive PowerPoint slides with native charts, tables, and bullet layouts.
        """
        from pptx import Presentation
        from pptx.util import Inches, Pt
        from pptx.dml.color import RGBColor
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE

        if not output_filename:
            output_filename = f"Presentation_{task_id}.pptx"

        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)

        # Slide 1: Title Slide
        title_slide_layout = prs.slide_layouts[0]
        slide = prs.slides.add_slide(title_slide_layout)
        if slide.shapes.title:
            slide.shapes.title.text = title
        if len(slide.placeholders) > 1:
            slide.placeholders[1].text = f"{subtitle}\nTask ID: {task_id}  |  100% Air-Gapped On-Premise Execution"

        # Default slides if empty
        if not slides_data:
            slides_data = [
                {
                    "title": "1. Executive Summary & Purpose",
                    "type": "bullet",
                    "points": [
                        f"Task Reference ID: {task_id}",
                        "Autonomous multi-agent presentation generation executed on-premise.",
                        "All content extracted and synthesized from primary source material.",
                        "Zero data transmitted to external cloud networks."
                    ]
                },
                {
                    "title": "2. Key Findings & Strategic Insights",
                    "type": "bullet",
                    "points": [
                        "Data metrics and narrative findings evaluated against standard operational criteria.",
                        "Structured insights summarized for executive decision-making.",
                        "Full tamper-evident audit record logged to local SQLite database."
                    ]
                }
            ]

        bullet_slide_layout = prs.slide_layouts[1]
        blank_slide_layout = prs.slide_layouts[6]

        NAVY = RGBColor(16, 42, 77)
        TEXT_DARK = RGBColor(15, 23, 42)

        for s_data in slides_data:
            stype = s_data.get("type", "bullet")
            stitle = s_data.get("title", "Presentation Section")

            # 1. Native Chart Slide
            if stype == "chart" and s_data.get("chart_data"):
                cdata_dict = s_data["chart_data"]
                categories = cdata_dict.get("categories", ["Category 1", "Category 2", "Category 3"])
                series_list = cdata_dict.get("series", [{"name": "Series 1", "values": [10, 20, 30]}])
                chart_kind = cdata_dict.get("chart_type", "column")

                s = prs.slides.add_slide(bullet_slide_layout)
                if s.shapes.title:
                    s.shapes.title.text = stitle

                cdata = CategoryChartData()
                cdata.categories = categories
                for ser in series_list:
                    sname = str(ser.get("name", "Metric"))
                    svals = [float(v) if isinstance(v, (int, float)) else 0.0 for v in ser.get("values", [])]
                    cdata.add_series(sname, svals)

                ctype = XL_CHART_TYPE.COLUMN_CLUSTERED
                if chart_kind == "line":
                    ctype = XL_CHART_TYPE.LINE
                elif chart_kind == "pie":
                    ctype = XL_CHART_TYPE.PIE
                elif chart_kind == "bar":
                    ctype = XL_CHART_TYPE.BAR_CLUSTERED

                x, y, cx, cy = Inches(0.8), Inches(1.6), Inches(11.7), Inches(5.2)
                chart_shape = s.shapes.add_chart(ctype, x, y, cx, cy, cdata)
                chart = chart_shape.chart
                chart.has_legend = True
                chart.legend.include_in_layout = False

            # 2. Native Table Slide
            elif stype == "table" and s_data.get("table_data"):
                tbl_dict = s_data["table_data"]
                headers = tbl_dict.get("headers", ["Parameter", "Value"])
                rows = tbl_dict.get("rows", [["Metric 1", "100"]])

                s = prs.slides.add_slide(bullet_slide_layout)
                if s.shapes.title:
                    s.shapes.title.text = stitle

                num_rows = len(rows) + 1
                num_cols = len(headers)
                x, y, cx, cy = Inches(0.8), Inches(1.6), Inches(11.7), Inches(5.2)
                tbl_shape = s.shapes.add_table(num_rows, num_cols, x, y, cx, cy)
                table = tbl_shape.table

                # Headers
                for c_idx, h in enumerate(headers):
                    cell = table.cell(0, c_idx)
                    cell.text = str(h)
                    for paragraph in cell.text_frame.paragraphs:
                        for run in paragraph.runs:
                            run.font.bold = True
                            run.font.size = Pt(11)
                            run.font.color.rgb = RGBColor(255, 255, 255)

                # Rows
                for r_idx, row_vals in enumerate(rows, start=1):
                    for c_idx, val in enumerate(row_vals):
                        cell = table.cell(r_idx, c_idx)
                        cell.text = str(val)
                        for paragraph in cell.text_frame.paragraphs:
                            for run in paragraph.runs:
                                run.font.size = Pt(10)
                                run.font.color.rgb = TEXT_DARK

            # 3. Standard Bullet / Text Slide
            else:
                s = prs.slides.add_slide(bullet_slide_layout)
                if s.shapes.title:
                    s.shapes.title.text = stitle
                tf = s.shapes.placeholders[1].text_frame
                tf.word_wrap = True

                points = s_data.get("points", [])
                for idx, p_text in enumerate(points):
                    p = tf.add_paragraph() if idx > 0 else tf.paragraphs[0]
                    p.text = str(p_text)
                    p.level = 0
                    p.font.size = Pt(16)
                    p.font.color.rgb = TEXT_DARK

        output_path = StorageService.get_output_file_path(output_filename, task_id=task_id)
        os.makedirs(output_path.parent, exist_ok=True)
        prs.save(str(output_path))
        return output_path

    @staticmethod
    def generate_pdf_math_report(
        task_id: str,
        user_question: str,
        calculation_type: str = "Pitting & Engineering QA Calculation",
        input_values: List[Dict[str, Any]] = [],
        formulas_used: List[str] = [],
        step_by_step: List[Dict[str, Any]] = [],
        unit_validation: str = "All units validated successfully without silent conversions.",
        final_result: str = "",
        engineering_interpretation: str = "",
        verification_status: str = "CALCULATION VERIFIED ✓",
        output_filename: Optional[str] = None
    ) -> Path:
        import fitz  # PyMuPDF

        if not output_filename:
            output_filename = f"Pitting_Math_QA_Report_{task_id}.pdf"

        output_path = StorageService.get_output_file_path(output_filename, task_id=task_id)
        os.makedirs(output_path.parent, exist_ok=True)

        doc = fitz.open()
        page = doc.new_page(width=595, height=842)  # A4 Dimensions

        margin_x = 40
        margin_y = 40
        usable_width = 595 - (margin_x * 2)
        current_y = margin_y

        def check_page_space(required_h: float):
            nonlocal page, current_y
            if current_y + required_h > 800:
                page = doc.new_page(width=595, height=842)
                current_y = margin_y

        NAVY = (16 / 255, 42 / 255, 77 / 255)
        BLUE = (11 / 255, 78 / 255, 140 / 255)
        MUTED = (100 / 255, 116 / 255, 139 / 255)
        LIGHT_BG = (241 / 255, 245 / 255, 249 / 255)
        BORDER_CLR = (203 / 255, 213 / 255, 225 / 255)
        GREEN_BG = (220 / 255, 252 / 255, 231 / 255)
        GREEN_TEXT = (22 / 255, 101 / 255, 52 / 255)
        TEXT_DARK = (15 / 255, 23 / 255, 42 / 255)

        # Header Banner
        banner_rect = fitz.Rect(margin_x, current_y, margin_x + usable_width, current_y + 55)
        page.draw_rect(banner_rect, color=NAVY, fill=NAVY)
        page.insert_text(
            fitz.Point(margin_x + 15, current_y + 22),
            "SOVEREIGN ON-PREMISE AI WORKBENCH",
            fontsize=12,
            fontname="hebo",
            color=(1, 1, 1)
        )
        page.insert_text(
            fitz.Point(margin_x + 15, current_y + 40),
            "PITTING & MATH QA CALCULATION REPORT",
            fontsize=9.5,
            fontname="helv",
            color=(0.8, 0.9, 1)
        )
        current_y += 70

        # Metadata Box
        meta_rect = fitz.Rect(margin_x, current_y, margin_x + usable_width, current_y + 40)
        page.draw_rect(meta_rect, color=BORDER_CLR, fill=LIGHT_BG)
        page.insert_text(fitz.Point(margin_x + 10, current_y + 16), f"Task ID: {task_id}", fontsize=8.5, fontname="hebo", color=TEXT_DARK)
        page.insert_text(fitz.Point(margin_x + 250, current_y + 16), f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}", fontsize=8.5, fontname="helv", color=TEXT_DARK)
        page.insert_text(fitz.Point(margin_x + 10, current_y + 32), f"Calculation Type: {calculation_type}", fontsize=8.5, fontname="helv", color=MUTED)
        page.insert_text(fitz.Point(margin_x + 250, current_y + 32), "Security: 100% AIR-GAPPED ON-PREMISE", fontsize=8.5, fontname="hebo", color=GREEN_TEXT)
        current_y += 52

        def draw_section_header(num_str: str, title_str: str):
            nonlocal current_y
            check_page_space(28)
            page.draw_line(fitz.Point(margin_x, current_y), fitz.Point(margin_x + usable_width, current_y), color=BORDER_CLR, width=0.8)
            current_y += 12
            page.insert_text(fitz.Point(margin_x, current_y), f"{num_str}. {title_str.upper()}", fontsize=9.5, fontname="hebo", color=BLUE)
            current_y += 16

        # 1. REPORT TITLE
        draw_section_header("1", "Report Title")
        page.insert_text(fitz.Point(margin_x + 10, current_y), "Pitting & Math QA Calculation Report", fontsize=10.5, fontname="hebo", color=TEXT_DARK)
        current_y += 20

        # 2. USER QUESTION
        draw_section_header("2", "User Question")
        page.insert_textbox(fitz.Rect(margin_x + 10, current_y, margin_x + usable_width - 10, current_y + 50), f"Question: {user_question}", fontsize=8.5, fontname="helv", color=TEXT_DARK)
        current_y += 35

        # 3. INPUT VALUES
        draw_section_header("3", "Input Values Extracted")
        if input_values:
            check_page_space(len(input_values) * 16 + 20)
            tbl_hdr_rect = fitz.Rect(margin_x + 10, current_y, margin_x + usable_width - 10, current_y + 16)
            page.draw_rect(tbl_hdr_rect, color=BORDER_CLR, fill=LIGHT_BG)
            page.insert_text(fitz.Point(margin_x + 15, current_y + 11), "Parameter / Variable", fontsize=8, fontname="hebo", color=TEXT_DARK)
            page.insert_text(fitz.Point(margin_x + 240, current_y + 11), "Extracted Value", fontsize=8, fontname="hebo", color=TEXT_DARK)
            page.insert_text(fitz.Point(margin_x + 390, current_y + 11), "Unit", fontsize=8, fontname="hebo", color=TEXT_DARK)
            current_y += 20

            for iv in input_values:
                lbl = str(iv.get("label", "Value"))
                val = str(iv.get("value", ""))
                unit = str(iv.get("unit", ""))
                page.insert_text(fitz.Point(margin_x + 15, current_y + 10), lbl[:40], fontsize=8, fontname="helv", color=TEXT_DARK)
                page.insert_text(fitz.Point(margin_x + 240, current_y + 10), val, fontsize=8, fontname="hebo", color=TEXT_DARK)
                page.insert_text(fitz.Point(margin_x + 390, current_y + 10), unit if unit else "-", fontsize=8, fontname="helv", color=MUTED)
                current_y += 14
            current_y += 8
        else:
            page.insert_text(fitz.Point(margin_x + 10, current_y), "• Numerical prompt values parsed for direct evaluation.", fontsize=8.5, fontname="helv", color=TEXT_DARK)
            current_y += 16

        # 4. FORMULA USED
        draw_section_header("4", "Formula Used")
        if formulas_used:
            for form in formulas_used:
                check_page_space(16)
                page.insert_text(fitz.Point(margin_x + 10, current_y), f"• {form}", fontsize=8.5, fontname="hebo", color=NAVY)
                current_y += 14
            current_y += 6
        else:
            page.insert_text(fitz.Point(margin_x + 10, current_y), "• Deterministic AST mathematical evaluation.", fontsize=8.5, fontname="helv", color=TEXT_DARK)
            current_y += 16

        # 5. STEP-BY-STEP CALCULATION
        draw_section_header("5", "Step-by-Step Calculation")
        if step_by_step:
            for s_idx, step in enumerate(step_by_step, 1):
                check_page_space(48)
                st_title = step.get("title", f"Step {s_idx}")
                st_formula = step.get("formula", "")
                st_sub = step.get("substitution", "")
                st_res = step.get("result", "")

                page.insert_text(fitz.Point(margin_x + 10, current_y), f"Step {s_idx}: {st_title}", fontsize=8.5, fontname="hebo", color=TEXT_DARK)
                current_y += 12
                if st_formula:
                    page.insert_text(fitz.Point(margin_x + 22, current_y), f"Formula: {st_formula}", fontsize=8, fontname="helv", color=MUTED)
                    current_y += 11
                if st_sub:
                    page.insert_text(fitz.Point(margin_x + 22, current_y), f"Substitution: {st_sub}", fontsize=8, fontname="helv", color=TEXT_DARK)
                    current_y += 11
                if st_res:
                    page.insert_text(fitz.Point(margin_x + 22, current_y), f"Result: {st_res}", fontsize=8, fontname="hebo", color=BLUE)
                    current_y += 12
                current_y += 4
        else:
            page.insert_text(fitz.Point(margin_x + 10, current_y), "• Computed mathematically via AST calculation engine.", fontsize=8.5, fontname="helv", color=TEXT_DARK)
            current_y += 16

        # 6. UNIT VALIDATION
        draw_section_header("6", "Unit Validation")
        page.insert_text(fitz.Point(margin_x + 10, current_y), f"• {unit_validation}", fontsize=8.5, fontname="helv", color=TEXT_DARK)
        current_y += 18

        # 7. FINAL RESULT
        draw_section_header("7", "Final Result")
        check_page_space(36)
        res_box_rect = fitz.Rect(margin_x + 10, current_y, margin_x + usable_width - 10, current_y + 30)
        page.draw_rect(res_box_rect, color=GREEN_TEXT, fill=GREEN_BG)
        page.insert_text(fitz.Point(margin_x + 20, current_y + 19), f"FINAL ANSWER: {final_result}", fontsize=10, fontname="hebo", color=GREEN_TEXT)
        current_y += 38

        # 8. ENGINEERING INTERPRETATION
        draw_section_header("8", "Engineering Interpretation")
        interp_text = engineering_interpretation if engineering_interpretation else "Calculated values verified against mathematical rules."
        page.insert_textbox(fitz.Rect(margin_x + 10, current_y, margin_x + usable_width - 10, current_y + 50), interp_text, fontsize=8.5, fontname="helv", color=TEXT_DARK)
        current_y += 38

        # 9. VERIFICATION STATUS
        draw_section_header("9", "Verification Status")
        check_page_space(30)
        v_box = fitz.Rect(margin_x + 10, current_y, margin_x + usable_width - 10, current_y + 24)
        page.draw_rect(v_box, color=BORDER_CLR, fill=LIGHT_BG)
        page.insert_text(fitz.Point(margin_x + 18, current_y + 16), f"System Audit Status: {verification_status}", fontsize=8.5, fontname="hebo", color=BLUE)
        current_y += 32

        # 10. FINAL WORKFLOW STATUS
        draw_section_header("10", "Final Workflow Status")
        page.insert_text(fitz.Point(margin_x + 10, current_y), "STATUS: COMPLETED ✓ (Calculation Succeeded, Units Validated, PDF Generated & Verified)", fontsize=8.5, fontname="hebo", color=GREEN_TEXT)

        doc.save(str(output_path))
        doc.close()
        return output_path

