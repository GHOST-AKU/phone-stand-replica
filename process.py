"""Face-tracking process for the PhoneStand software replica.

This keeps the original project's control loop recognizable while making the
camera endpoint and serial port configurable for Windows and repeatable tests.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from pathlib import Path

from phone_stand.controller import decide_command


LOGGER = logging.getLogger("phone_stand")
DEFAULT_URL = "http://172.20.10.3/capture"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="ESP32-CAM → MTCNN → Arduino L/R/N face-tracking loop"
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--url",
        default=os.getenv("PHONE_STAND_CAMERA_URL", DEFAULT_URL),
        help="ESP32-CAM /capture endpoint (default: %(default)s)",
    )
    source.add_argument(
        "--image",
        type=Path,
        help="repeat a local image instead of requesting ESP32-CAM",
    )
    parser.add_argument(
        "--serial-port",
        default=os.getenv("PHONE_STAND_SERIAL_PORT"),
        help="serial port such as COM5; required unless --dry-run is used",
    )
    parser.add_argument("--baudrate", type=int, default=9600)
    parser.add_argument("--serial-timeout", type=float, default=1.0)
    parser.add_argument("--camera-timeout", type=float, default=10.0)
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.20,
        help="normalized horizontal error needed to issue L/R (default: 0.20)",
    )
    parser.add_argument(
        "--max-size",
        type=int,
        default=500,
        help="maximum image edge passed to MTCNN (default: 500)",
    )
    parser.add_argument(
        "--min-probability",
        type=float,
        default=0.0,
        help="ignore detections below this MTCNN probability",
    )
    parser.add_argument("--dry-run", action="store_true", help="print commands")
    parser.add_argument("--headless", action="store_true", help="disable OpenCV window")
    parser.add_argument(
        "--max-frames",
        type=int,
        default=0,
        help="stop after N frames; 0 means run until q/Ctrl+C",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
    )
    return parser


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level),
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def run(args: argparse.Namespace) -> int:
    # Keep --help and argument validation usable before the optional vision
    # stack is installed. The original project also had a heavyweight model
    # dependency; importing it only when the loop starts makes setup clearer.
    import cv2

    from phone_stand.detector import MTCNNDetector
    from phone_stand.frame_source import ImageFileSource, HttpCaptureSource
    from phone_stand.render import annotate_image
    from phone_stand.serial_sink import DryRunSink, SerialSink

    if not 0 < args.threshold < 1:
        raise ValueError("--threshold must be between 0 and 1")
    if args.max_size < 64:
        raise ValueError("--max-size must be at least 64")
    if args.max_frames < 0:
        raise ValueError("--max-frames cannot be negative")
    if not args.dry_run and not args.serial_port:
        raise ValueError("--serial-port is required unless --dry-run is used")

    source = (
        ImageFileSource(args.image)
        if args.image
        else HttpCaptureSource(args.url, timeout=args.camera_timeout)
    )
    sink = (
        DryRunSink()
        if args.dry_run
        else SerialSink(args.serial_port, baudrate=args.baudrate, timeout=args.serial_timeout)
    )
    detector = MTCNNDetector(max_size=args.max_size, min_probability=args.min_probability)
    processed = 0
    started = time.monotonic()

    LOGGER.info("using camera source: %s", source.description)
    LOGGER.info("using command sink: %s", sink.description)

    try:
        while True:
            image = source.read()
            detection = detector.detect(image)
            result = decide_command(
                face_box=detection.box,
                image_size=detection.image.size,
                threshold=args.threshold,
                probability=detection.probability,
            )
            sink.send(result.command)
            processed += 1

            LOGGER.info(
                "frame=%d command=%s side=%s error=%+.1f%% confidence=%s",
                processed,
                result.command.value,
                result.side,
                result.horizontal_error * 100,
                "-" if result.probability is None else f"{result.probability:.3f}",
            )

            if not args.headless:
                debug_frame = annotate_image(detection, result)
                cv2.imshow("PhoneStand", debug_frame)
                if cv2.waitKey(10) & 0xFF == ord("q"):
                    break

            if args.max_frames and processed >= args.max_frames:
                break
    except KeyboardInterrupt:
        LOGGER.info("stopped by user")
    finally:
        sink.close()
        if not args.headless:
            cv2.destroyAllWindows()

    elapsed = max(time.monotonic() - started, 1e-6)
    LOGGER.info("processed %d frame(s) in %.2fs", processed, elapsed)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(args.log_level)
    try:
        return run(args)
    except Exception as exc:  # CLI boundary: provide a concise actionable error.
        LOGGER.error("%s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
