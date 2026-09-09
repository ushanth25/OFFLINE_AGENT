import os
from pathlib import Path
from typing import Optional, Dict, Any

class OCRService:
    _easyocr_reader = None
    _tried_init = False

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        easyocr_model_dir = Path.home() / ".EasyOCR" / "model"
        has_models = easyocr_model_dir.exists() and any(easyocr_model_dir.glob("*.pth"))
        try:
            import easyocr
            has_pkg = True
        except ImportError:
            has_pkg = False

        if has_pkg and has_models:
            return {
                "status": "READY",
                "message": "OCR: ✓ LOCAL ✓ NO DOWNLOAD REQUIRED",
                "download_required": False
            }
        elif not has_pkg:
            return {
                "status": "NOT_READY",
                "message": "OCR: ✗ NOT READY (Python package 'easyocr' is missing)",
                "download_required": False
            }
        else:
            return {
                "status": "NOT_READY",
                "message": "OCR: ✗ NOT READY (Required local model files .pth are missing in ~/.EasyOCR/model)",
                "download_required": True
            }

    @classmethod
    def get_reader(cls):
        if not cls._tried_init:
            cls._tried_init = True
            # Only load easyocr if models are already locally cached in ~/.EasyOCR/model
            easyocr_model_dir = Path.home() / ".EasyOCR" / "model"
            if easyocr_model_dir.exists() and any(easyocr_model_dir.glob("*.pth")):
                try:
                    import easyocr
                    cls._easyocr_reader = easyocr.Reader(['en'], gpu=False, download_enabled=False)
                except Exception:
                    cls._easyocr_reader = None
            else:
                cls._easyocr_reader = None
        return cls._easyocr_reader

    @classmethod
    def extract_text_from_image_structured(cls, image_path: Path) -> Dict[str, Any]:
        """
        Runs local OCR on an image file (JPG, PNG, JPEG) and returns structured status.
        """
        if not image_path.exists():
            return {
                "status": "FAILED",
                "error": f"Image file not found: {image_path.name}",
                "text": ""
            }

        # Check if EasyOCR models are present
        easyocr_model_dir = Path.home() / ".EasyOCR" / "model"
        if not (easyocr_model_dir.exists() and any(easyocr_model_dir.glob("*.pth"))):
            return {
                "status": "OCR_MODEL_NOT_INSTALLED_LOCALLY",
                "error": "EasyOCR model files (.pth) not found in ~/.EasyOCR/model.",
                "text": ""
            }

        try:
            import easyocr
            # Get or create reader
            reader = cls.get_reader()
            if not reader:
                return {
                    "status": "OCR_UNAVAILABLE",
                    "error": "Failed to initialize EasyOCR reader.",
                    "text": ""
                }
            
            results = reader.readtext(str(image_path), detail=0)
            text_val = " ".join(results) if results else ""
            return {
                "status": "SUCCESS",
                "text": text_val,
                "engine": "EasyOCR",
                "file_processed": image_path.name
            }
        except Exception as e:
            return {
                "status": "OCR_UNAVAILABLE",
                "error": f"OCR processing failed: {str(e)}",
                "text": ""
            }

    @classmethod
    def extract_text_from_image(cls, image_path: Path) -> str:
        """
        Wrapper keeping backward compatibility returning raw string text.
        """
        res = cls.extract_text_from_image_structured(image_path)
        return res.get("text", "")

    @classmethod
    def process_pdf_page_ocr_structured(cls, pdf_path: Path, page_number: int) -> Dict[str, Any]:
        """
        Renders a PDF page to image via PyMuPDF fitz, then runs local OCR.
        """
        if not pdf_path.exists():
            return {
                "status": "FAILED",
                "error": f"PDF file not found: {pdf_path.name}",
                "text": ""
            }
        try:
            import pymupdf
            doc = pymupdf.open(pdf_path)
            page = doc[page_number - 1]
            pix = page.get_pixmap()
            temp_img_path = pdf_path.parent / f"temp_page_{page_number}.png"
            pix.save(str(temp_img_path))
            doc.close()

            ocr_res = cls.extract_text_from_image_structured(temp_img_path)

            if temp_img_path.exists():
                os.remove(temp_img_path)

            return ocr_res
        except Exception as e:
            return {
                "status": "FAILED",
                "error": f"PDF page conversion or OCR failed: {str(e)}",
                "text": ""
            }

    @classmethod
    def process_pdf_page_ocr(cls, pdf_path: Path, page_number: int) -> str:
        """
        Wrapper keeping backward compatibility returning raw string text.
        """
        res = cls.process_pdf_page_ocr_structured(pdf_path, page_number)
        return res.get("text", "")

