"""Singleton YOLO11s-cls inference service for WheatAI."""
from __future__ import annotations

import io
import os
import time
from typing import Any

os.environ.setdefault("YOLO_AUTOINSTALL", "false")

import torch
from PIL import Image, UnidentifiedImageError
from ultralytics import YOLO

from .config import CLASS_CATALOG, IMG_SIZE, MODEL_PATH


class WheatClassifierService:
    """Loads the trained YOLO11s-cls checkpoint once and runs image classification."""

    def __init__(self) -> None:
        self.model: YOLO | None = None
        self.device: str | int = 0 if torch.cuda.is_available() else "cpu"
        self.device_name: str = (
            torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
        )
        self.class_names: dict[int, str] = {}
        self.loaded: bool = False
        self.load_error: str | None = None

    def load(self) -> None:
        if self.loaded and self.model is not None:
            return
        if not MODEL_PATH.exists():
            self.load_error = f"Trained YOLO11s-cls checkpoint not found at {MODEL_PATH}"
            raise FileNotFoundError(self.load_error)
        self.model = YOLO(str(MODEL_PATH))
        self.class_names = dict(self.model.names)
        self.loaded = True
        self.load_error = None

    def predict_bytes(self, image_bytes: bytes) -> dict[str, Any]:
        if not self.loaded or self.model is None:
            raise RuntimeError(self.load_error or "Model is not loaded")

        try:
            with Image.open(io.BytesIO(image_bytes)) as img:
                img.verify()
            with Image.open(io.BytesIO(image_bytes)) as img:
                rgb_image = img.convert("RGB")
                width, height = rgb_image.size
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise ValueError("Uploaded file is not a valid readable image.") from exc

        t0 = time.perf_counter()
        results = self.model.predict(
            source=rgb_image,
            imgsz=IMG_SIZE,
            device=self.device,
            verbose=False,
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        if not results or results[0].probs is None:
            raise RuntimeError("Model returned no classification probabilities.")

        probs = results[0].probs
        top1_idx = int(probs.top1)
        top1_conf = float(probs.top1conf.item())
        predicted_class = self.class_names.get(top1_idx, str(top1_idx))

        top_indices = [int(i) for i in probs.top5]
        top_confs = [float(c) for c in probs.top5conf.tolist()]
        top_predictions = []
        for idx, conf in zip(top_indices, top_confs):
            cname = self.class_names.get(idx, str(idx))
            cat = CLASS_CATALOG.get(cname, {}).get("category", "disease")
            top_predictions.append(
                {
                    "class_name": cname,
                    "category": cat,
                    "confidence": round(conf, 6),
                    "confidence_pct": round(conf * 100, 2),
                }
            )

        category = CLASS_CATALOG.get(predicted_class, {}).get("category", "disease")
        return {
            "predicted_class": predicted_class,
            "category": category,
            "confidence": round(top1_conf, 6),
            "confidence_pct": round(top1_conf * 100, 2),
            "top_predictions": top_predictions,
            "inference_ms": elapsed_ms,
            "image_dimensions": {"width": width, "height": height},
            "model_info": {
                "architecture": "YOLO11s-cls",
                "checkpoint": MODEL_PATH.name,
                "imgsz": IMG_SIZE,
                "device": self.device_name,
                "localization_supported": False,
            },
        }


classifier_service = WheatClassifierService()
