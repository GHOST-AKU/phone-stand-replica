"""Frame sources matching the original ESP32-CAM single-capture endpoint."""

from __future__ import annotations

from pathlib import Path
from urllib import request

import cv2
import numpy as np


class FrameSourceError(RuntimeError):
    """Raised when a camera frame cannot be obtained or decoded."""


class HttpCaptureSource:
    def __init__(self, url: str, timeout: float = 10.0) -> None:
        self.url = url
        self.timeout = timeout
        self.description = url

    def read(self) -> np.ndarray:
        try:
            with request.urlopen(self.url, timeout=self.timeout) as response:
                payload = response.read()
        except Exception as exc:
            raise FrameSourceError(f"failed to read camera frame from {self.url}: {exc}") from exc
        return decode_jpeg(payload, self.url)


class ImageFileSource:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.description = str(path)
        if not path.is_file():
            raise FrameSourceError(f"image file does not exist: {path}")

    def read(self) -> np.ndarray:
        frame = cv2.imread(str(self.path), cv2.IMREAD_COLOR)
        if frame is None:
            raise FrameSourceError(f"failed to decode image file: {self.path}")
        return frame


def decode_jpeg(payload: bytes, source: str = "camera") -> np.ndarray:
    if not payload:
        raise FrameSourceError(f"empty image response from {source}")
    buffer = np.frombuffer(payload, dtype=np.uint8)
    frame = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if frame is None:
        raise FrameSourceError(f"response from {source} is not a decodable image")
    return frame

