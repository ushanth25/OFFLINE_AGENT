from pathlib import Path
from typing import List, Dict, Any
from agents.base_agent import BaseAgent
from llm.vision_model import VisionModel
from llm.defect_classifier import CLEAN, DefectClassifier
from agents.decision_engine import DecisionEngine
from backend.services.storage_service import StorageService

class VisionAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Vision Agent",
            description="Analyzes inspection photographs and visual media locally."
        )

    def execute(self, task_id: str, prompt: str, file_names: List[str]) -> Dict[str, Any]:
        image_results = []
        findings = []
        image_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
        
        for fname in file_names:
            ext = Path(fname).suffix.lower()
            if ext in image_exts:
                img_path = StorageService.get_task_file_path(task_id, fname)
                finding = self._classify(img_path)
                findings.append(finding)
                # The vision LLM only describes photos the classifier cannot judge; on steel it calls nearly everything "scratches"
                if DecisionEngine.PHOTO_NOT_ASSESSED in finding:
                    finding += "\n" + VisionModel.analyze_image(img_path, prompt=prompt).get("analysis", "")
                image_results.append(finding)

        full_vision_analysis = "\n\n".join(image_results) if image_results else "No image files provided."

        return {
            "agent": self.name,
            "image_analysis": full_vision_analysis,
            "defect_findings": "\n".join(findings)
        }

    @staticmethod
    def _classify(img_path: Path) -> str:
        """One line for the decision engine."""
        try:
            result = DefectClassifier.classify(img_path)
        except Exception as e:
            return f"{DecisionEngine.PHOTO_NOT_ASSESSED}: classifier error ({type(e).__name__})."
        if result["class"] is None:
            return f"{DecisionEngine.PHOTO_NOT_ASSESSED}: the classifier is not certain about this picture."
        if result["class"] == CLEAN:
            return f"{DecisionEngine.PHOTO_CLEAN}: the surface matches real clean steel."
        return f"Photo classifier result: {result['defect']} found."
