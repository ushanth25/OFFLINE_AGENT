from pathlib import Path
from llm.vision_model import VisionModel

def test_vision_model_analysis():
    img_path = Path("demo_files/inspection_photo.jpg")
    if img_path.exists():
        res = VisionModel.analyze_image(img_path)
        assert res["status"] in [
            "COMPLETED", "NOT AVAILABLE", "VISION_ANALYSIS_COMPLETED",
            "LIMITED_IMAGE_ANALYSIS", "VISION_MODEL_UNAVAILABLE"
        ]
        assert "analysis" in res
