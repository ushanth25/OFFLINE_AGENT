from pathlib import Path
from typing import List, Dict, Any
from agents.base_agent import BaseAgent
from llm.vision_model import VisionModel
from backend.services.storage_service import StorageService

class VisionAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Vision Agent",
            description="Analyzes inspection photographs and visual media locally."
        )

    def execute(self, task_id: str, prompt: str, file_names: List[str]) -> Dict[str, Any]:
        image_results = []
        image_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
        
        for fname in file_names:
            ext = Path(fname).suffix.lower()
            if ext in image_exts:
                img_path = StorageService.get_task_file_path(task_id, fname)
                res = VisionModel.analyze_image(img_path, prompt=prompt)
                image_results.append(res.get("analysis", ""))

        full_vision_analysis = "\n\n".join(image_results) if image_results else "No image files provided."

        return {
            "agent": self.name,
            "image_analysis": full_vision_analysis
        }
