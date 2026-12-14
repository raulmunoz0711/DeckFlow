import asyncio

from app import identification as reader


def test_current_and_non_sample_pikachu_use_exact_live_print(monkeypatch):
    reads = ["BASIC Pikachu HP 60", "Gnaw 10", "089 / 198"]
    monkeypatch.setattr(reader, "_ocr_candidates", lambda *_: reads)
    monkeypatch.setattr(reader, "catalog_candidates", lambda *_, **__: [])
    requests = []

    async def lookup(query):
        requests.append(query)
        return [{"card_name": "Pikachu", "tcgdex_id": "en:fake-test", "match_basis": "exact_number"}]

    monkeypatch.setattr(reader, "live_candidates", lookup)
    rows, source = asyncio.run(reader.identify_card_candidates(b"fake", already_cropped=True))
    assert requests == ["Pikachu 089/198"]
    assert rows[0]["card_name"] == "Pikachu"
    assert "live TCGdex" in source


def test_name_without_number_is_not_an_exact_print(monkeypatch):
    monkeypatch.setattr(reader, "_ocr_candidates", lambda *_: ["Pikachu"])
    monkeypatch.setattr(reader, "catalog_candidates", lambda *_, **__: [
        {"card_name": "Pikachu", "tcgdex_id": "en:fake-test", "match_basis": "exact_number"}])
    rows, _ = asyncio.run(reader.identify_card_candidates(b"fake"))
    assert rows[0]["match_basis"] == "name"
