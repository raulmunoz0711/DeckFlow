import cv2
import numpy as np
import pytest

from app import video_processing as scan
from test_shipped_samples import sample_folder  # noqa: F401


def placed_card(path, width=270, height=378):
    frame = np.full((480, 640, 3), 22, np.uint8)
    img = cv2.resize(cv2.imread(str(path)), (width, height))
    y, x = (480-height)//2, (640-width)//2
    frame[y:y+height, x:x+width] = img
    return frame


def test_scan_rejects_tiny_interior(sample_folder):
    assert scan.scan_observation(placed_card(sample_folder / "charizard_front.jpg", 100, 140)) is None


@pytest.mark.parametrize("both", [True, False])
def test_auto_scan_no_flip_timestamp(sample_folder, monkeypatch, both):
    front = placed_card(sample_folder / "charizard_front.jpg")
    back = placed_card(sample_folder / "card-back.png")

    def observations(path, *, visitor):
        # Back-first deliberately verifies that time/order does not assign faces.
        for i, frame in enumerate(([back]*3 if both else []) + [front]*3):
            visitor(i/2, frame)

    monkeypatch.setattr(scan, "extract_frames", observations)
    if not both:
        with pytest.raises(ValueError, match="verify the full back"):
            scan.process_single_video("unused.mp4")
        return
    cards, evidence = scan.process_single_video("unused.mp4")
    assert len(cards) == 2
    assert all(len(views) == 3 and all(v["face_crop"].startswith("data:image/") for v in views)
               for views in evidence.values())
