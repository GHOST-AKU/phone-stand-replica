"""MTCNN adapter for the same detector used by the source project."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np
from PIL import Image


@dataclass(frozen=True)
class DetectionFrame:
    image: Image.Image
    box: tuple[float, float, float, float] | None
    probability: float | None
    landmarks: tuple[tuple[float, float], ...]


class MTCNNDetector:
    def __init__(self, max_size: int = 500, min_probability: float = 0.0) -> None:
        if max_size < 64:
            raise ValueError("max_size must be at least 64")
        if not 0 <= min_probability <= 1:
            raise ValueError("min_probability must be between 0 and 1")

        # Import lazily so --help and the controller unit tests do not require
        # PyTorch to initialize.
        import torch
        from facenet_pytorch import MTCNN

        self.max_size = max_size
        self.min_probability = min_probability
        device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
        print(f"Using {device}")
        self.model = MTCNN(select_largest=False, device=device)

    def detect(self, frame_bgr: np.ndarray) -> DetectionFrame:
        if frame_bgr is None or frame_bgr.size == 0:
            raise ValueError("frame is empty")

        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb)
        resampling = getattr(Image, "Resampling", Image).LANCZOS
        image.thumbnail((self.max_size, self.max_size), resampling)
        image = image.convert("RGB")

        boxes, probabilities, landmarks = self.model.detect(image, landmarks=True)
        box = _first_box(boxes)
        probability = _first_probability(probabilities)
        points = _first_landmarks(landmarks)
        if probability is not None and probability < self.min_probability:
            box = None
            probability = None
            points = ()

        return DetectionFrame(
            image=image,
            box=box,
            probability=probability,
            landmarks=points,
        )


def _first_box(boxes: Any) -> tuple[float, float, float, float] | None:
    if boxes is None or len(boxes) == 0:
        return None
    return tuple(float(value) for value in boxes[0][:4])  # type: ignore[return-value]


def _first_probability(probabilities: Any) -> float | None:
    if probabilities is None or len(probabilities) == 0 or probabilities[0] is None:
        return None
    return float(probabilities[0])


def _first_landmarks(landmarks: Any) -> tuple[tuple[float, float], ...]:
    if landmarks is None or len(landmarks) == 0 or landmarks[0] is None:
        return ()
    return tuple((float(point[0]), float(point[1])) for point in landmarks[0])

