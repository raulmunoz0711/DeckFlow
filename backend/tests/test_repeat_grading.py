from types import SimpleNamespace

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import main
from test_shipped_samples import sample_folder  # noqa: F401


@pytest.fixture
def faces(monkeypatch):
    monkeypatch.setattr(main, "RECENT_SCANS", [])
    generator = np.random.default_rng(7)
    a, b = [cv2.resize(generator.integers(45, 181, (112, 80, 3), dtype=np.uint8), (600, 840)) for _ in range(2)]
    return a, b


def reading(grade, *, scratch=0, evaluable=1, quality=90):
    return SimpleNamespace(grade=grade, scores={"Photo quality":quality,"Centering":94,"Corners":92,"Edges":90},
                           measurements={"surface_scratch_penalty":scratch,"surface_evaluable":evaluable})


def test_near_identical_clean_scan_holds_borderline_increase(faces):
    front, back = faces
    key = "printing-a"
    assert main.smooth_repeat(key, front, back, reading(8.5)) == 8.5
    assert main.smooth_repeat(key, front+5, back+5, reading(9)) == 8.5
    assert main.smooth_repeat(key, front, back, reading(9.5)) == 9.5


@pytest.mark.parametrize("scratch,evaluable,quality", [(1.0, 1, 95), (0, 0, 95), (0, 1, 55)])
def test_no_lock_on_surface_warning_or_bad_capture(faces, scratch, evaluable, quality):
    key = "printing-a"
    main.smooth_repeat(key, *faces, reading(8.5))
    assert main.smooth_repeat(key, *faces, reading(9, scratch=scratch, evaluable=evaluable, quality=quality)) == 9
    assert main.RECENT_SCANS == []


def test_never_discard_a_downgrade_or_use_printing_alone(faces):
    front, back = faces
    key = "printing-a"
    main.smooth_repeat(key, front, back, reading(9))
    scratched = front.copy()
    cv2.line(scratched, (100,240), (365,360), (225,225,225), 2)
    assert main.smooth_repeat(key, scratched, back, reading(8.5,scratch=1)) == 8.5
    main.smooth_repeat(key, front, back, reading(8.5))
    assert main.smooth_repeat(key, np.roll(front,50,axis=1), back, reading(9)) == 9
    assert main.smooth_repeat(key, front, back, reading(8.5)) == 8.5


def test_identical_resubmission_reuses_grade(sample_folder, monkeypatch):
    monkeypatch.setattr(main, "RECENT_SCANS", [])
    monkeypatch.setattr(main, "REPEAT_REPORTS", {})
    async def offline_prices(*args):
        return 0., 0., "offline test"
    monkeypatch.setattr(main, "get_prices", offline_prices)
    files = {side: (f"{side}.jpg", (sample_folder / f"charizard_{side}.jpg").read_bytes(), "image/jpeg")
             for side in ("front", "back")}
    with TestClient(main.app) as client:
        first = client.post("/api/assessments", files=files)
        assert first.status_code == 200, first.text
        def unexpected(*args):
            pytest.fail("Exact repeat unnecessarily reran grading")
        monkeypatch.setattr(main, "analyze_crops", unexpected)
        second = client.post("/api/assessments", files=files)
    assert second.status_code == 200, second.text
    for field in ("estimated_grade", "assessment_id", "measurements", "defects"):
        assert second.json()[field] == first.json()[field]
