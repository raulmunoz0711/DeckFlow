from pathlib import Path

import cv2
import numpy as np
import pytest

from app.grading import _extract_card, _surface_evidence, analyze_crops


def _card():
    card = np.full((840, 600, 3), (105, 145, 195), dtype=np.uint8)
    cv2.rectangle(card, (25, 32), (574, 807), (45, 90, 105), 4)
    cv2.putText(card, "DECKFLOW", (135, 355), cv2.FONT_HERSHEY_SIMPLEX, 1.65, (212, 229, 237), 4)
    return card


def _surface_message(result):
    return next(item["result"] for item in result.defects if item["category"] == "Surface")


def test_one_sided_scratch_lowers_grade(monkeypatch):
    monkeypatch.setenv("DECKFLOW_CLIP_CONDITION_DIAGNOSTIC", "0")
    clean = _card()
    scratched = clean.copy()
    cv2.line(scratched, (100, 440), (510, 690), (244, 244, 244), 5, cv2.LINE_AA)
    baseline = analyze_crops(clean, clean, True, True)
    damaged = analyze_crops(scratched, clean, True, True)
    assert baseline.measurements["surface_scratch_penalty"] == 0
    assert damaged.measurements["surface_scratch_penalty"] >= .50
    assert damaged.grade <= baseline.grade - .5
    assert "Front: 1 possible scratch/crease" in _surface_message(damaged)
    assert "Back: no strong scratch signal" in _surface_message(damaged)


def test_broad_light_patch_and_printed_color_transition_are_not_scratch_penalties():
    card = _card()
    cv2.fillConvexPoly(card, np.array([(70, 100), (530, 240), (530, 105)]), (177, 55, 48))
    cv2.ellipse(card, (260, 585), (80, 50), -26, 0, 360, (254, 254, 254), -1)
    assert _surface_evidence(card, True) == (0., 0)


def test_unclear_face_does_not_pass_surface_check_or_penalize_grade():
    card = _card()
    front = cv2.GaussianBlur(card, (45, 45), 8)
    result = analyze_crops(front, card, True, True)
    assert result.measurements["surface_evaluable"] == 0
    assert result.measurements["surface_scratch_penalty"] == 0
    assert "Front: unassessable" in _surface_message(result)
    assert _surface_evidence(card, False) is None


def test_stock_artwork_not_reported_as_scratched_and_simulated_back_mark_detected():
    samples = Path(__file__).resolve().parents[2] / "sample_data"
    if not samples.is_dir():
        pytest.skip("Shipped sample photos are not mounted")
    for name in ("charizard_front.jpg", "charizard_back.jpg", "psyduck_front.jpg", "psyduck_back.jpg"):
        image, found = _extract_card(cv2.imread(str(samples / name)), back="back" in name)
        assert _surface_evidence(image, found) == (0., 0), name
        if name == "charizard_back.jpg":
            cv2.line(image, (100, 440), (520, 670), (250, 250, 250), 5, cv2.LINE_AA)
            penalty, count = _surface_evidence(image, found)
            assert penalty >= .50 and count == 1
