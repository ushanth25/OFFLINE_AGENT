#!/usr/bin/env python3
"""Builds llm/defect_model.npz from training_data/<class>/, then scores it on photos it never saw."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.config import DEFECT_MODEL_PATH, DEFECT_TRAINING_DIR
from llm.defect_classifier import DefectClassifier

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}


def pixels(path: Path) -> bytes:
    with Image.open(path) as img:
        return img.convert("L").tobytes()


def photos_in(folder: Path):
    return [p for p in sorted(folder.glob("*/*")) if p.suffix.lower() in EXTENSIONS and not p.parent.name.startswith("_")]


def main():
    held_out = photos_in(DEFECT_TRAINING_DIR / "_held_out")
    test_photos = photos_in(BASE_DIR / "test_data" / "neu_surface_defects")
    reserved = {pixels(p) for p in held_out + test_photos + sorted((BASE_DIR / "demo_inputs").rglob("*.jpg"))}
    photos = [p for p in photos_in(DEFECT_TRAINING_DIR) if pixels(p) not in reserved]
    if not photos:
        sys.exit(f"No training photos found in {DEFECT_TRAINING_DIR}/<class>/")
    with ProcessPoolExecutor(6) as pool:
        features = list(pool.map(DefectClassifier.features, photos, chunksize=20))
    np.savez_compressed(DEFECT_MODEL_PATH, features=np.array(features, dtype=np.float32), labels=np.array([p.parent.name for p in photos]))
    print(f"Trained on {len(photos)} photos, kept out {len(reserved)} test and demo photos. Saved {DEFECT_MODEL_PATH.name}")

    for folder in sorted({p.parent for p in test_photos + held_out}):
        answers = [str(DefectClassifier.classify(p)["class"]) for p in test_photos + held_out if p.parent == folder]
        print(f"  {folder.name:20} " + ", ".join(f"{a}: {answers.count(a)}" for a in sorted(set(answers))))


if __name__ == "__main__":
    main()
