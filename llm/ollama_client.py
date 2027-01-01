import os
import base64
import time
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import requests
import numpy as np
from backend.config import (
    OLLAMA_BASE_URL,
    OLLAMA_TEXT_MODEL,
    OLLAMA_CODE_MODEL,
    OLLAMA_PLANNER_MODEL,
    OLLAMA_VISION_MODEL,
    OLLAMA_EMBED_MODEL,
    USE_OLLAMA,
    OLLAMA_REQUEST_TIMEOUT
)

logger = logging.getLogger("ollama_client")

class OllamaClient:
    """
    Client for interacting with local Ollama instance:
    - Text/Reasoning & Synthesis: Qwen 3 8B (qwen3:8b) / Qwen 2.5 7B
    - Code Generation & Fixing: Qwen 2.5-Coder 7B (qwen2.5-coder:7b)
    - Multimodal Vision & Defect Inspector: Qwen 2.5-VL 3B (qwen2.5vl:3b)
    - Vector Embeddings: nomic-embed-text
    """
    _last_health_check_time: float = 0.0
    _is_healthy_cached: bool = False
    _HEALTH_CACHE_TTL: float = 3.0

    @classmethod
    def is_enabled(cls) -> bool:
        return USE_OLLAMA

    @classmethod
    def get_base_url(cls) -> str:
        url = OLLAMA_BASE_URL.rstrip("/")
        if "localhost" in url:
            url = url.replace("localhost", "127.0.0.1")
        return url

    @classmethod
    def is_healthy(cls, force_refresh: bool = False) -> bool:
        if not cls.is_enabled():
            return False

        now = time.time()
        if not force_refresh and (now - cls._last_health_check_time) < cls._HEALTH_CACHE_TTL:
            return cls._is_healthy_cached

        cls._last_health_check_time = now
        try:
            # Ollama answers slowly while loading a model; a short timeout here looked like "not installed"
            res = requests.get(f"{cls.get_base_url()}/api/tags", timeout=10.0)
            cls._is_healthy_cached = (res.status_code == 200)
        except Exception:
            cls._is_healthy_cached = False

        return cls._is_healthy_cached

    @classmethod
    def list_models(cls) -> List[str]:
        if not cls.is_healthy():
            return []
        try:
            res = requests.get(f"{cls.get_base_url()}/api/tags", timeout=10.0)
            if res.status_code == 200:
                data = res.json()
                return [m.get("name", "") for m in data.get("models", [])]
        except Exception:
            pass
        return []

    @classmethod
    def is_model_available(cls, model_name: str) -> bool:
        installed = cls.list_models()
        if not installed:
            return False
        base_name = model_name.split(":")[0]
        for m in installed:
            if m == model_name or m.startswith(f"{base_name}:") or base_name in m:
                return True
        fallbacks_map = {
            "qwen3": ["qwen2.5:7b", "qwen2.5", "qwen:7b", "qwen"],
            "qwen3:8b": ["qwen2.5:7b", "qwen2.5", "qwen:7b", "qwen"],
            "qwen2.5vl:3b": ["qwen2.5-vl:3b", "qwen2.5vl", "qwen2.5-vl", "llava"],
            "qwen2.5-coder:7b": ["qwen2.5:7b", "qwen-coder", "coder"],
            "nomic-embed-text": ["nomic-embed-text:latest", "all-minilm", "bge"]
        }
        for target in fallbacks_map.get(model_name, fallbacks_map.get(base_name, [])):
            t_base = target.split(":")[0]
            for m in installed:
                if m == target or m.startswith(f"{t_base}:") or t_base in m:
                    return True
        return False

    @classmethod
    def resolve_model(cls, preferred: str, fallbacks: List[str] = []) -> str:
        installed = cls.list_models()
        if not installed:
            return preferred
        default_fallbacks = {
            "qwen3:8b": ["qwen2.5:7b", "qwen2.5", "qwen2.5-coder:7b"],
            "qwen2.5-coder:7b": ["qwen2.5:7b", "qwen3:8b"],
            "qwen2.5vl:3b": ["qwen2.5-vl:3b", "llava"],
            "nomic-embed-text": ["nomic-embed-text:latest"]
        }
        all_targets = [preferred] + fallbacks + default_fallbacks.get(preferred, [])
        for target in all_targets:
            base = target.split(":")[0]
            for m in installed:
                if m == target or m.startswith(f"{base}:") or base in m:
                    return m
        return preferred

    @classmethod
    def generate(
        cls,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = -1
    ) -> Optional[str]:
        if not cls.is_healthy():
            return None

        preferred_model = model or OLLAMA_TEXT_MODEL
        model_to_use = cls.resolve_model(preferred_model, ["qwen3:8b", "qwen2.5:7b", "qwen2.5-coder:7b"])
        
        payload: Dict[str, Any] = {
            "model": model_to_use,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "2h",
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                # 8192 spills an 8B model out of a 6 GB GPU, but 4096 silently drops the start of a long prompt
                "num_ctx": 4096 if len(prompt) + len(system_prompt or "") < 9000 else 8192
            }
        }
        if model_to_use.startswith("qwen3"):
            payload["think"] = False
        if system_prompt:
            payload["system"] = system_prompt

        try:
            res = requests.post(
                f"{cls.get_base_url()}/api/generate",
                json=payload,
                timeout=OLLAMA_REQUEST_TIMEOUT
            )
            if res.status_code == 200:
                data = res.json()
                return data.get("response", "").strip()
        except Exception as e:
            logger.warning(f"Ollama generation failed for model {model_to_use}: {e}")
        return None

    @classmethod
    def analyze_image(
        cls,
        image_path: Path,
        prompt: str = "Perform a detailed visual inspection of this component. Identify any defects, anomalies, wear, or operational status and transcribe any visible labels or text.",
        model: Optional[str] = None
    ) -> Optional[str]:
        if not cls.is_healthy() or not image_path.exists():
            return None

        preferred_model = model or OLLAMA_VISION_MODEL
        model_to_use = cls.resolve_model(preferred_model, ["qwen2.5vl:3b", "qwen2.5-vl:3b", "qwen-vl"])

        try:
            with open(image_path, "rb") as img_f:
                b64_image = base64.b64encode(img_f.read()).decode("utf-8")

            payload = {
                "model": model_to_use,
                "prompt": prompt,
                "images": [b64_image],
                "stream": False,
                "options": {
                    "temperature": 0.1
                }
            }

            res = requests.post(
                f"{cls.get_base_url()}/api/generate",
                json=payload,
                timeout=OLLAMA_REQUEST_TIMEOUT
            )
            if res.status_code == 200:
                data = res.json()
                return data.get("response", "").strip()
        except Exception as e:
            logger.warning(f"Ollama vision analysis failed for model {model_to_use}: {e}")
        return None

    @classmethod
    def embed_texts(
        cls,
        texts: List[str],
        model: Optional[str] = None
    ) -> Optional[np.ndarray]:
        if not cls.is_healthy() or not texts:
            return None

        preferred_model = model or OLLAMA_EMBED_MODEL
        model_to_use = cls.resolve_model(preferred_model, ["nomic-embed-text", "nomic-embed-text:latest", "all-minilm"])
        embeddings_list = []

        try:
            # 1. Try Ollama /api/embed batch endpoint
            res = requests.post(
                f"{cls.get_base_url()}/api/embed",
                json={"model": model_to_use, "input": texts},
                timeout=OLLAMA_REQUEST_TIMEOUT
            )
            if res.status_code == 200:
                data = res.json()
                raw_embeds = data.get("embeddings", [])
                if raw_embeds and len(raw_embeds) == len(texts):
                    return np.array(raw_embeds, dtype=np.float32)

            # 2. Fallback to /api/embeddings endpoint
            for text in texts:
                single_res = requests.post(
                    f"{cls.get_base_url()}/api/embeddings",
                    json={"model": model_to_use, "prompt": text},
                    timeout=10.0
                )
                if single_res.status_code == 200:
                    emb = single_res.json().get("embedding", [])
                    if emb:
                        embeddings_list.append(emb)
                    else:
                        return None
                else:
                    return None

            if len(embeddings_list) == len(texts):
                return np.array(embeddings_list, dtype=np.float32)
        except Exception as e:
            logger.warning(f"Ollama embedding failed for model {model_to_use}: {e}")
        return None
