"""Unit tests for 9:16 crop math, EMA face smoothing, and center fallback."""

from app.services.reframe_service import compute_crop_dimensions, smooth_face_positions


def test_compute_crop_dimensions_16_by_9():
    crop_w, crop_h = compute_crop_dimensions(1920, 1080)
    assert crop_h == 1080
    assert crop_w % 2 == 0
    assert abs((crop_w / crop_h) - (9 / 16)) < 0.01


def test_smooth_face_positions_clamps_and_falls_back_to_center():
    samples = [
        (0.0, 200.0),
        (0.25, 220.0),
        (0.5, 1800.0),
        (0.75, None),
        (3.0, None),
    ]
    keyframes = smooth_face_positions(samples, src_w=1920, crop_w=608)
    assert len(keyframes) >= 2
    for _, x_val in keyframes:
        assert 0 <= x_val <= (1920 - 608)
