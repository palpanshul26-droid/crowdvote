"""AI Smart 9:16 Reframe using MediaPipe BlazeFace (0.10 & 1.x) / OpenCV + EMA smoothing."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)

BLAZEFACE_TFLITE_URL = (
    "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite"
)


@dataclass
class ReframePlan:
    crop_w: int
    crop_h: int
    default_x: int
    default_y: int
    keyframes: list[tuple[float, int]]  # (timestamp_sec, crop_x)
    faces_detected: int


def compute_crop_dimensions(src_w: int, src_h: int) -> tuple[int, int]:
    """Compute largest even 9:16 crop rectangle inside (src_w, src_h)."""
    target_ratio = 9.0 / 16.0
    src_ratio = src_w / max(1, src_h)

    if src_ratio >= target_ratio:
        crop_h = src_h - (src_h % 2)
        crop_w = int(round(crop_h * target_ratio))
        crop_w -= crop_w % 2
        crop_w = max(2, min(crop_w, src_w - (src_w % 2)))
    else:
        crop_w = src_w - (src_w % 2)
        crop_h = int(round(crop_w / target_ratio))
        crop_h -= crop_h % 2
        crop_h = max(2, min(crop_h, src_h - (src_h % 2)))

    return crop_w, crop_h


def smooth_face_positions(
    samples: list[tuple[float, float | None]],
    src_w: int,
    crop_w: int,
    alpha: float = 0.16,
    hold_seconds: float = 1.5,
) -> list[tuple[float, int]]:
    """Apply EMA smoothing to raw face center-X samples with center fallback."""
    max_x = max(0, src_w - crop_w)
    center_x = max_x / 2.0
    ema_x = center_x
    last_face_time: float | None = None
    keyframes: list[tuple[float, int]] = []
    last_emitted_x: int | None = None

    for ts, face_cx in samples:
        if face_cx is not None:
            raw_x = max(0.0, min(float(max_x), face_cx - (crop_w / 2.0)))
            ema_x = (alpha * raw_x) + ((1.0 - alpha) * ema_x)
            last_face_time = ts
        elif last_face_time is None or (ts - last_face_time) > hold_seconds:
            ema_x = (0.06 * center_x) + (0.94 * ema_x)

        rounded_x = int(round(max(0.0, min(float(max_x), ema_x))))
        if last_emitted_x is None or abs(rounded_x - last_emitted_x) >= 2:
            keyframes.append((round(ts, 3), rounded_x))
            last_emitted_x = rounded_x

    return keyframes


def _ensure_blazeface_model() -> Path | None:
    """Locate or lazily download MediaPipe BlazeFace short-range TFLite model."""
    env_path = os.getenv("BLAZEFACE_MODEL_PATH", "")
    if env_path and Path(env_path).is_file():
        return Path(env_path)

    model_dir = settings.WORK_DIR / "models"
    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / "blaze_face_short_range.tflite"
    if model_path.is_file() and model_path.stat().st_size > 10_000:
        return model_path

    try:
        import httpx

        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            resp = client.get(BLAZEFACE_TFLITE_URL)
            resp.raise_for_status()
            model_path.write_bytes(resp.content)
        return model_path
    except Exception as exc:
        logger.info("BlazeFace TFLite unavailable (%s); using OpenCV Haar fallback.", exc)
        return None


def _build_face_detector():
    """Return a callable (rgb_frame, src_w) -> face_cx | None plus cleanup fn."""
    import cv2

    try:
        import mediapipe as mp

        # Legacy MediaPipe 0.10.x API
        if hasattr(mp, "solutions") and hasattr(mp.solutions, "face_detection"):
            detector = mp.solutions.face_detection.FaceDetection(
                model_selection=0, min_detection_confidence=0.5
            )

            def detect_legacy(rgb_frame, src_w: int) -> float | None:
                res = detector.process(rgb_frame)
                if not res.detections:
                    return None
                best = max(
                    res.detections,
                    key=lambda d: (
                        d.location_data.relative_bounding_box.width
                        * d.location_data.relative_bounding_box.height
                    ),
                )
                bbox = best.location_data.relative_bounding_box
                return max(0.0, min(1.0, bbox.xmin + bbox.width / 2.0)) * src_w

            return detect_legacy, detector.close

        # Modern MediaPipe 1.x Tasks API
        model_path = _ensure_blazeface_model()
        if model_path is not None:
            from mediapipe.tasks.python import BaseOptions
            from mediapipe.tasks.python import vision

            options = vision.FaceDetectorOptions(
                base_options=BaseOptions(model_asset_path=str(model_path)),
                min_detection_confidence=0.5,
            )
            detector = vision.FaceDetector.create_from_options(options)

            def detect_tasks(rgb_frame, src_w: int) -> float | None:
                h, w = rgb_frame.shape[:2]
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
                res = detector.detect(mp_image)
                if not res.detections:
                    return None
                best = max(
                    res.detections,
                    key=lambda d: d.bounding_box.width * d.bounding_box.height,
                )
                cx_norm = (best.bounding_box.origin_x + best.bounding_box.width / 2.0) / max(1, w)
                return max(0.0, min(1.0, cx_norm)) * src_w

            return detect_tasks, detector.close
    except Exception as exc:
        logger.warning("MediaPipe init fallback (%s); switching to OpenCV Haar.", exc)

    # Zero-download OpenCV Haar Cascade fallback
    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(str(cascade_path))

    def detect_haar(rgb_frame, src_w: int) -> float | None:
        h, w = rgb_frame.shape[:2]
        gray = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2GRAY)
        faces = cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=4, minSize=(28, 28))
        if len(faces) == 0:
            return None
        x, _, fw, _ = max(faces, key=lambda f: f[2] * f[3])
        cx_norm = (x + fw / 2.0) / max(1, w)
        return max(0.0, min(1.0, cx_norm)) * src_w

    return detect_haar, lambda: None


def analyze_face_tracking(
    video_path: Path,
    src_w: int,
    src_h: int,
    fps: float,
    sample_hz: float = 4.0,
) -> ReframePlan:
    """Detect speaker faces every N frames and build EMA-smoothed crop keyframes."""
    crop_w, crop_h = compute_crop_dimensions(src_w, src_h)
    default_x = max(0, (src_w - crop_w) // 2)
    default_y = max(0, (src_h - crop_h) // 2)

    try:
        import cv2
    except Exception as exc:
        logger.warning("OpenCV unavailable (%s); falling back to center crop.", exc)
        return ReframePlan(crop_w, crop_h, default_x, default_y, [], 0)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return ReframePlan(crop_w, crop_h, default_x, default_y, [], 0)

    sample_step = max(1, int(round(max(1.0, fps) / sample_hz)))
    samples: list[tuple[float, float | None]] = []
    faces_detected = 0
    detect_fn = None
    close_fn = lambda: None

    try:
        detect_fn, close_fn = _build_face_detector()
        frame_idx = 0
        while True:
            grabbed = cap.grab()
            if not grabbed:
                break
            if frame_idx % sample_step == 0:
                ok, frame = cap.retrieve()
                if not ok or frame is None:
                    break
                h, w = frame.shape[:2]
                if w > 480:
                    scale = 480.0 / w
                    small = cv2.resize(frame, (480, max(2, int(h * scale))))
                else:
                    small = frame
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                face_cx = detect_fn(rgb, src_w)
                if face_cx is not None:
                    faces_detected += 1
                samples.append((frame_idx / max(1.0, fps), face_cx))
            frame_idx += 1
    except Exception as exc:
        logger.warning("Face detection failed (%s); using center crop.", exc)
        return ReframePlan(crop_w, crop_h, default_x, default_y, [], 0)
    finally:
        cap.release()
        try:
            close_fn()
        except Exception:
            pass

    if faces_detected == 0 or not samples:
        return ReframePlan(crop_w, crop_h, default_x, default_y, [], 0)

    keyframes = smooth_face_positions(samples, src_w=src_w, crop_w=crop_w)
    return ReframePlan(
        crop_w=crop_w,
        crop_h=crop_h,
        default_x=keyframes[0][1] if keyframes else default_x,
        default_y=default_y,
        keyframes=keyframes,
        faces_detected=faces_detected,
    )


def write_sendcmd_script(plan: ReframePlan, cmd_file: Path) -> Path | None:
    """Write an FFmpeg sendcmd file to animate crop x smoothly without frame buffering."""
    if not plan.keyframes or len(plan.keyframes) <= 1:
        return None
    lines = [f"{ts:.3f} crop x {x_val};" for ts, x_val in plan.keyframes]
    cmd_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return cmd_file
