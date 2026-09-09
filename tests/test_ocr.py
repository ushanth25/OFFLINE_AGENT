from pathlib import Path
from ocr.ocr_service import OCRService

def test_ocr_service():
    img_path = Path("demo_files/inspection_photo.jpg")
    if img_path.exists():
        text = OCRService.extract_text_from_image(img_path)
        assert isinstance(text, str)
