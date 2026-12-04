"""Translate a detected face position into the original L/R/N protocol."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Sequence


class MotorCommand(str, Enum):
    LEFT = "L"
    RIGHT = "R"
    NOTHING = "N"


@dataclass(frozen=True)
class TrackingDecision:
    command: MotorCommand
    horizontal_error: float
    side: str
    image_center: tuple[float, float]
    face_center: tuple[float, float]
    box: tuple[float, float, float, float] | None
    probability: float | None


def _as_box(face_box: Sequence[float] | None) -> tuple[float, float, float, float] | None:
    if face_box is None or len(face_box) < 4:
        return None
    return tuple(float(value) for value in face_box[:4])  # type: ignore[return-value]


def decide_command(
    face_box: Sequence[float] | None,
    image_size: tuple[int, int],
    threshold: float = 0.20,
    probability: float | None = None,
) -> TrackingDecision:
    """Return the same direction decision as the original ``process.py``.

    The error is normalized by the image half-width, so ``-0.2`` and ``+0.2``
    are the original 20% left/right dead-band boundaries.
    """

    width, height = image_size
    if width <= 0 or height <= 0:
        raise ValueError("image_size must contain positive width and height")
    if not 0 < threshold < 1:
        raise ValueError("threshold must be between 0 and 1")

    center = (width / 2.0, height / 2.0)
    box = _as_box(face_box)
    if box is None:
        return TrackingDecision(
            command=MotorCommand.NOTHING,
            horizontal_error=0.0,
            side="CENTER",
            image_center=center,
            face_center=center,
            box=None,
            probability=None,
        )

    left, top, right, bottom = box
    face_center = ((left + right) / 2.0, (top + bottom) / 2.0)
    horizontal_error = (face_center[0] - center[0]) / center[0]

    if horizontal_error < -threshold:
        command = MotorCommand.LEFT
    elif horizontal_error > threshold:
        command = MotorCommand.RIGHT
    else:
        command = MotorCommand.NOTHING

    side = "LEFT" if horizontal_error < 0 else "RIGHT" if horizontal_error > 0 else "CENTER"
    return TrackingDecision(
        command=command,
        horizontal_error=horizontal_error,
        side=side,
        image_center=center,
        face_center=face_center,
        box=box,
        probability=probability,
    )

