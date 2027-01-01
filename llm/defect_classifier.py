from functools import lru_cache
from pathlib import Path
from typing import Dict, Any, List

import numpy as np
from PIL import Image
from backend.config import DEFECT_MODEL_PATH

# Unseen NEU photos sit within 3.7 of a training photo; anything beyond this is a different kind of picture
MAX_KNOWN_DISTANCE = 6.0
# Measured on unseen photos: with all 7 neighbours clean, about 2% of real defects pass as clean
CLEAN_NEIGHBOURS = 7
CLEAN = "clean_steel"
LABELS = {"pitted_surface": "pitting", "rolled_in_scale": "rolled-in scale"}


class DefectClassifier:
    """
    Nearest-neighbour steel surface classifier. Its training file is built by scripts/train_defect_classifier.py
    from the labelled photos in training_data/<class>/, so the photos are not needed at run time.
    """

    @staticmethod
    def features(image_path: Path) -> np.ndarray:
        from skimage.feature import graycomatrix, graycoprops, local_binary_pattern
        with Image.open(image_path) as img:
            gray = np.array(img.convert("L").resize((200, 200)))
        values: List[float] = []
        for radius in (1, 2, 4):
            pattern = local_binary_pattern(gray, 8, radius, "uniform")
            values += list(np.histogram(pattern, 10, (0, 10), density=True)[0])
        angles = [0, np.pi / 4, np.pi / 2, 3 * np.pi / 4]
        glcm = graycomatrix((gray // 8).astype(np.uint8), [1, 3, 8], angles, 32, True, True)
        for prop in ("contrast", "homogeneity", "correlation", "energy"):
            table = graycoprops(glcm, prop)
            values += list(table.mean(1)) + list(table.std(1))
        values += [gray.mean(), gray.std()] + list(np.percentile(gray, [1, 10, 50, 90, 99]))
        return np.array(values)

    @staticmethod
    @lru_cache(maxsize=1)
    def _model():
        with np.load(DEFECT_MODEL_PATH) as data:
            raw, labels = data["features"], data["labels"]
        mean, std = raw.mean(0), raw.std(0) + 1e-9
        return (raw - mean) / std, labels, mean, std

    @classmethod
    def classify(cls, image_path: Path) -> Dict[str, Any]:
        """`class` is a defect class, "clean_steel", or None when the photo is unfamiliar or the answer is not certain."""
        train, labels, mean, std = cls._model()
        distances = np.linalg.norm(train - (cls.features(image_path) - mean) / std, axis=1)
        order = np.argsort(distances)
        label = str(labels[order[0]])
        if distances[order[0]] > MAX_KNOWN_DISTANCE or label == "other_steel_defect":
            label = None
        elif label == CLEAN and not (labels[order[:CLEAN_NEIGHBOURS]] == CLEAN).all():
            label = None
        return {
            "class": label,
            "defect": LABELS.get(label, label) if label != CLEAN else None,
            "distance": round(float(distances[order[0]]), 2)
        }
