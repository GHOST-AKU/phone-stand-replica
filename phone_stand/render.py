"""Debug rendering equivalent to the original OpenCV preview window."""

from __future__ import annotations

import cv2
import numpy as np
from PIL import ImageDraw

from phone_stand.controller import TrackingDecision
from phone_stand.detector import DetectionFrame


def annotate_image(detection: DetectionFrame, decision: TrackingDecision) -> np.ndarray:
    image = detection.image.copy()
    draw = ImageDraw.Draw(image)

    if decision.box is not None:
        draw.rectangle(decision.box, outline=(0, 255, 255), width=2)
        for x, y in detection.landmarks:
            radius = 2
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(0, 255, 0))

    center_x, center_y = decision.image_center
    face_x, face_y = decision.face_center
    radius = 5
    draw.ellipse(
        (center_x - radius, center_y - radius, center_x + radius, center_y + radius),
        fill=(0, 0, 255),
    )
    draw.ellipse(
        (face_x - radius, face_y - radius, face_x + radius, face_y + radius),
        fill=(0, 255, 255),
    )

    cv_image = np.array(image)
    return cv2.cvtColor(cv_image, cv2.COLOR_RGB2BGR)

