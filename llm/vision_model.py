import os
from pathlib import Path
from typing import Dict, Any, Optional
from ocr.ocr_service import OCRService
from llm.ollama_client import OllamaClient

class VisionModel:
    @classmethod
    def get_status(cls) -> str:
        if OllamaClient.is_healthy() and OllamaClient.is_model_available("qwen2.5vl:3b"):
            return "OLLAMA Qwen 2.5-VL 3B (Multimodal Visual Inspector) ✓"
        return "Vision Model: ✗ NOT READY (Ollama / qwen2.5vl:3b Unavailable)"

    @classmethod
    def analyze_image(cls, image_path: Path, prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        Analyzes an image file using Ollama Qwen 2.5-VL 3B if available,
        or local PIL / image metadata + local OCR fallback.
        """
        if not image_path.exists():
            return {
                "status": "VISION_MODEL_UNAVAILABLE",
                "reason": f"Image file not found: {image_path.name}",
                "observation": "N/A",
                "ocr_text": "",
                "metadata": {},
                "analysis": "VISION MODEL: NOT AVAILABLE — Image file missing."
            }

        # Check image basic info with PIL
        width, height, format_type, mode = 0, 0, "UNKNOWN", "UNKNOWN"
        metadata = {}
        try:
            from PIL import Image
            with Image.open(image_path) as img:
                width, height = img.size
                format_type = img.format
                mode = img.mode
                metadata = {
                    "dimensions": f"{width}x{height}",
                    "format": format_type,
                    "mode": mode,
                    "filename": image_path.name
                }
        except Exception:
            pass

        # Try multimodal visual inspection with Ollama Qwen 2.5-VL 3B
        if OllamaClient.is_healthy():
            if prompt and len(prompt.strip()) > 3:
                vision_prompt = (
                    f"User Request / Specific Instruction: {prompt.strip()}\n\n"
                    "You are an industrial equipment and safety inspection expert. "
                    "Analyze this inspection photograph according to the user request. "
                    "1. Identify any visible damage, wear, corrosion, cracks, or loose fittings. "
                    "2. Transcribe any equipment tags, serial numbers, warning signs, or gauge readings visible. "
                    "3. Conclude with a safety/operational status (e.g. Normal, Warning, Critical)."
                )
            else:
                vision_prompt = (
                    "You are an industrial equipment and safety inspection expert. "
                    "Analyze this inspection photograph in detail. "
                    "1. Identify any visible damage, wear, corrosion, cracks, or loose fittings. "
                    "2. Transcribe any equipment tags, serial numbers, warning signs, or gauge readings visible. "
                    "3. Conclude with a safety/operational status (e.g. Normal, Warning, Critical)."
                )
            vl_response = OllamaClient.analyze_image(image_path, prompt=vision_prompt)
            if vl_response and len(vl_response.strip()) > 20:
                full_analysis = (
                    f"Multimodal Visual Inspection (Qwen 2.5-VL 3B) for {image_path.name}:\n"
                    f"- Image Properties: {width}x{height} pixels ({format_type})\n"
                    f"- Visual Assessment & OCR Details:\n{vl_response}"
                )
                return {
                    "status": "VISION_ANALYSIS_COMPLETED",
                    "model": "Qwen 2.5-VL 3B",
                    "observation": vl_response,
                    "ocr_text": "",
                    "metadata": metadata,
                    "analysis": full_analysis
                }

        # Fallback local OCR & feature extraction
        try:
            ocr_res = OCRService.extract_text_from_image_structured(image_path)
            ocr_text = ocr_res.get("text", "")
            
            if ocr_res.get("status") == "SUCCESS" and ocr_text.strip():
                status = "LIMITED_IMAGE_ANALYSIS"
                observation = "No local vision model active. Extracted embedded text labels via OCR."
                analysis_text = (
                    f"Visual Inspection Analysis (LIMITED_IMAGE_ANALYSIS) for {image_path.name}:\n"
                    f"- Image Dimensions: {width}x{height} pixels ({format_type}, {mode} mode)\n"
                    f"- Visual OCR Extracted Label/Text: '{ocr_text}'\n"
                    f"- Surface/Component Condition: Actual vision analysis unavailable. Local OCR extracted tag text."
                )
            else:
                status = "VISION_MODEL_UNAVAILABLE"
                observation = "N/A"
                analysis_text = (
                    f"Visual Inspection Analysis (VISION_MODEL_UNAVAILABLE) for {image_path.name}:\n"
                    f"- Image Dimensions: {width}x{height} pixels ({format_type}, {mode} mode)\n"
                    f"- Visual OCR: Unavailable ({ocr_res.get('status', 'FAILED')})\n"
                    f"- Surface/Component Condition: Local vision model and OCR are both unavailable."
                )

            return {
                "status": status,
                "model": "Local OCR + Feature Analyzer Fallback",
                "observation": observation,
                "ocr_text": ocr_text,
                "metadata": metadata,
                "analysis": analysis_text
            }
        except Exception as e:
            return {
                "status": "VISION_MODEL_UNAVAILABLE",
                "reason": str(e),
                "observation": "N/A",
                "ocr_text": "",
                "metadata": metadata,
                "analysis": f"VISION MODEL: FAILED — {str(e)}"
            }

