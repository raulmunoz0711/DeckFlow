from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main


@pytest.fixture
def sample_folder():
    for parent in Path(__file__).resolve().parents:
        folder = parent / "sample_data"
        if folder.is_dir():
            return folder
    pytest.skip("Shipped sample photos are not mounted in this test environment")


def photo(name, data):
    return name, data, "image/jpeg"


@pytest.mark.parametrize(
    "stem,old_ui_id,card_name,number,tcgdex_id",
    [
        ("charizard", "charizard-ex-223", "Charizard V", "018/159", "en:swsh12.5-018"),
        ("exeggcute", "pikachu-160", "Exeggcute", "52/64", "en:base2-52"),
        ("psyduck", "umbreon-vmax-215", "Psyduck", "33/149", "en:bw7-33"),
    ],
)
def test_real_shipped_sample_analysis(sample_folder, monkeypatch, stem, old_ui_id, card_name, number, tcgdex_id):
    monkeypatch.setenv("DECKFLOW_AI_ENABLED", "0")
    monkeypatch.setattr(main, "REPEAT_REPORTS", {})

    async def no_quote(profile, grade):
        assert profile["tcgdex_id"] == tcgdex_id
        return 0.0, 0.0, "Test: quote unavailable"

    async def no_ocr(*args, **kwargs):
        pytest.fail("Verified sample must not depend on OCR, catalog sync, or network availability")

    monkeypatch.setattr(main, "get_prices", no_quote)
    monkeypatch.setattr(main, "identify_card_candidates", no_ocr)
    client = TestClient(main.app)
    response = client.post(
        "/api/assessments",
        files={
            side: photo(f"{stem}_{side}.jpg", (sample_folder / f"{stem}_{side}.jpg").read_bytes())
            for side in ("front", "back")
        },
        data={"card_id": old_ui_id, "card_hint": "Incorrect hint 999/999", "set_hint": "Wrong set"},
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["card_name"] == card_name
    assert result["card_number"] == number
    assert "Verified built-in sample photos" in result["identification_mode"]
    assert 1 <= result["estimated_grade"] <= 10
    assert result["front_preview"] and result["back_preview"]


def test_sample_requires_both_exact_photos(sample_folder):
    front = (sample_folder / "charizard_front.jpg").read_bytes()
    back = (sample_folder / "charizard_back.jpg").read_bytes()
    different_back = (sample_folder / "psyduck_back.jpg").read_bytes()
    assert main._verified_sample(front, back)["card_name"] == "Charizard V"
    assert main._verified_sample(front, different_back) is None
    assert main._verified_sample(front + b"other", back) is None


def test_sample_keeps_grade_when_price_client_cannot_start(sample_folder, monkeypatch, tmp_path):
    from app import pricing

    monkeypatch.setenv("DECKFLOW_AI_ENABLED", "0")
    monkeypatch.setattr(main, "REPEAT_REPORTS", {})
    monkeypatch.setattr(pricing, "CACHE_DB", tmp_path / "prices.sqlite3")

    def missing_proxy_dependency(*args, **kwargs):
        raise ImportError("Proxy transport dependency unavailable")

    monkeypatch.setattr(pricing.httpx, "AsyncClient", missing_proxy_dependency)
    response = TestClient(main.app).post(
        "/api/assessments",
        files={
            side: photo(f"charizard_{side}.jpg", (sample_folder / f"charizard_{side}.jpg").read_bytes())
            for side in ("front", "back")
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["card_name"] == "Charizard V"
    assert response.json()["raw_market_price"] == 0.0
