from __future__ import annotations

import re
import asyncio
import sqlite3
from difflib import SequenceMatcher

import cv2
import numpy as np
import pytesseract
from starlette.concurrency import run_in_threadpool

from app.catalog import candidates as catalog_candidates, count as catalog_count, live_candidates
from app.grading import _extract_card
from app.pricing import CardSearchError, has_api_key, search_cards

NO_KEY_MODE = "Automatic identification is off: JUSTTCG_API_KEY is not set. Add it to .env and restart Docker, or type the card name/number"
OCR_NO_MATCH = "OCR could not confidently identify this card"


def _ocr_candidates(data: bytes, already_cropped=False) -> list[str]:
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        return []
    lines: list[str] = []
    card = image if already_cropped else _extract_card(image)[0]
    # Browser cameras can report orientation inconsistently. OCR every rotation
    # and favor card-name/collector-number lines when searching JustTCG.
    for rotated in (card, cv2.rotate(card, cv2.ROTATE_90_CLOCKWISE), cv2.rotate(card, cv2.ROTATE_180), cv2.rotate(card, cv2.ROTATE_90_COUNTERCLOCKWISE)):
        areas = [rotated[: int(rotated.shape[0] * .32)], rotated[int(rotated.shape[0] * .68):]]
        for area in areas:
            area = cv2.resize(area, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
            gray = cv2.cvtColor(area, cv2.COLOR_BGR2GRAY)
            text = pytesseract.image_to_string(gray, config="--psm 6")
            lines.extend(re.sub(r"[^A-Za-z0-9 /.'-]", " ", x).strip() for x in text.splitlines())
    return [x for x in lines if len(x) >= 3]


def _profile(card: dict) -> dict:
    card_set = card.get("set") or {}
    return {
        "card_name": card.get("name") or card.get("card_name") or "Unidentified Pokémon card",
        "set_name": card_set.get("name") if isinstance(card_set, dict) else (card_set or card.get("set_name") or "Unknown set"),
        "card_number": str(card.get("number") or card.get("card_number") or "Unknown number"),
        "variant": card.get("rarity") or card.get("variant") or "Pokémon TCG card",
        "justtcg_id": card.get("id") or card.get("slug"),
    }


def _norm_number(value: str) -> str:
    """'087/130' and '87/130' are the same collector number."""
    return re.sub(r"\b0+(\d)", r"\1", value.strip().lower())


def _match_basis(query: str, card: dict) -> str:
    """'number' only when a collector number in the query equals the card's; otherwise just 'name'."""
    found = re.search(r"\b\d{1,3}/\d{1,3}\b", query.lower())
    number = str(card.get("number") or card.get("card_number") or "")
    return "number" if found and _norm_number(found.group(0)) == _norm_number(number) else "name"


def _plausible_match(candidate: str, card: dict) -> bool:
    candidate_clean = re.sub(r"[^a-z0-9/]", " ", candidate.lower())
    name = str(card.get("name") or card.get("card_name") or "").lower()
    number = str(card.get("number") or card.get("card_number") or "").lower()
    number_match = re.search(r"\b\d{1,3}/\d{1,3}\b", candidate_clean)
    if number_match:
        return _norm_number(number_match.group(0)) == _norm_number(number)
    words = [word for word in candidate_clean.split() if len(word) >= 3 and not word.isdigit()]
    return bool(name) and any(word in name or SequenceMatcher(None, word, name).ratio() >= .72 for word in words)


async def identify_card_candidates(front_data: bytes, hint: str = "", *, already_cropped=False) -> tuple[list[dict], str]:
    matches: list[dict] = []
    seen: set[str] = set()
    async def add_results(query: str, require_similarity: bool) -> None:
        for card in await search_cards(query):
            if require_similarity and not _plausible_match(query, card):
                continue
            profile = {**_profile(card), "match_basis": _match_basis(query, card)}
            key = str(profile.get("justtcg_id") or f'{profile["card_name"]}:{profile["card_number"]}')
            if key not in seen:
                seen.add(key)
                matches.append(profile)
            if len(matches) >= 6:
                return

    # Without a key every JustTCG search returns nothing, so running ~5-9 s of OCR
    # first would only delay a guaranteed miss. Say why instead.
    # DECKFLOW_TCGDEX_CATALOG_V1: local data works without JustTCG credentials.
    try:
        local = catalog_candidates(hint) if hint.strip() else []
        local_ready = bool(catalog_count())
    except (OSError, sqlite3.Error):
        local, local_ready = [], False
    if local:
        return local, "Local TCGdex catalog (user supplied hint; confirm printing)"
    if not has_api_key():
        # Try OCR even without a pricing key, when local catalog has been synced.
        if local_ready:
            try:
                lines = await run_in_threadpool(_ocr_candidates, front_data, already_cropped)
                number_pattern = r"\b\d{1,4}\s*/\s*\d{1,4}\b"
                numbers = list(dict.fromkeys(m for line in lines for m in re.findall(number_pattern, line)))[:6]
                for line in lines[:18]:
                    if re.search(number_pattern, line):
                        continue
                    for number in numbers:
                        exact = [item for item in catalog_candidates(f"{line} {number}")
                                 if item.get("match_basis") == "exact_number"]
                        if exact:
                            return exact, "OCR name and collector number + local TCGdex"
                for line in lines[:10]:
                    local = catalog_candidates(line)
                    if local:
                        return local, "OCR + local TCGdex catalog; confirm printing"
            except Exception:
                pass
        return [], "No local catalog match (sync data first); JustTCG optional"

    try:
        if hint.strip():
            await add_results(hint.strip(), False)
            if matches:
                return matches, "User-assisted JustTCG candidate search"

        lines = _ocr_candidates(front_data)
        # Try the cleanest short OCR lines first. Long rules text makes poor search input.
        candidates = sorted(lines, key=lambda x: (not bool(re.search(r"\d{1,3}/\d{1,3}", x)), abs(len(x) - 14)))
        for candidate in candidates[:8]:
            await add_results(candidate, True)
            if len(matches) >= 6:
                break
    except CardSearchError as exc:
        # Keep whatever was found before the failure; never crash the whole assessment.
        return matches, f"Automatic identification unavailable: {exc}"
    if not matches and local_ready:
        try:
            for line in _ocr_candidates(front_data)[:10]:
                local = catalog_candidates(line)
                if local:
                    return local, "OCR + local TCGdex catalog; confirm printing"
        except Exception:
            pass
    return matches, "AI-assisted OCR + JustTCG candidate search" if matches else OCR_NO_MATCH


async def identify_card(front_data: bytes, hint: str = "") -> tuple[dict | None, str]:
    matches, mode = await identify_card_candidates(front_data, hint)
    return (matches[0] if matches else None), mode


# DECKFLOW_STABILIZE_2026 — catalog-first, strict number matching.
_original_identify_card_candidates = identify_card_candidates

def _print_queries(lines):
    """Separate the title/HP header from the collector number in the footer."""
    numbers = list(dict.fromkeys(re.sub(r"\s+", "", n) for line in lines
                                for n in re.findall(r"\b\d{1,4}\s*/\s*\d{1,4}\b", line)))
    titles = []
    for line in lines:
        header = re.search(r"^\s*(?:BASIC\s+)?([A-Za-z][A-Za-z0-9 .'-]{2,30}?)\s*(?:HP\s*\d{1,3}|\d{1,3}\s*HP)\b", line, re.I)
        if header:
            titles.append(header[1].strip())
    titles = list(dict.fromkeys(titles))
    return [f"{title} {number}" for title in titles[:2] for number in numbers[:2]]

def _read_selected_name(region):
    gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    return [line.strip() for line in pytesseract.image_to_string(gray, config="--psm 7").splitlines() if line.strip()]


async def _recognize_print(front_data, already_cropped, name_region=None):
    try:
        lines = await run_in_threadpool(_ocr_candidates, front_data, already_cropped)
    except (cv2.error, pytesseract.TesseractError, OSError):
        return [], OCR_NO_MATCH
    if name_region is not None:
        try:
            selected = await run_in_threadpool(_read_selected_name, name_region)
        except (cv2.error, pytesseract.TesseractError, OSError):
            selected = []
        lines = selected + lines
    queries = _print_queries(lines)
    titles = []
    for line in lines[:18]:
        clean = re.sub(r"^\s*BASIC\s+", "", line, flags=re.I)
        clean = re.split(r"\s+(?:HP\s*\d+|\d+\s*HP|\d+\b)", clean, maxsplit=1, flags=re.I)[0].strip()
        if re.fullmatch(r"[A-Za-z][A-Za-z .'-]{2,30}", clean):
            titles.append(clean)
    titles = list(dict.fromkeys(titles))[:6]
    numbers = list(dict.fromkeys(re.sub(r"\s+", "", n) for line in lines for n in re.findall(r"\b\d{1,4}\s*/\s*\d{1,4}\b", line)))[:2]
    queries = queries or list(dict.fromkeys(f"{t} {n}" for t in titles[:3] for n in numbers))[:6]
    verified = {}
    for query in queries:
        try:
            rows = await run_in_threadpool(catalog_candidates, query)
        except (OSError, sqlite3.Error):
            rows = []
        for row in rows:
            if row.get("match_basis") == "exact_number":
                verified[row["tcgdex_id"]] = row
    if verified:
        return list(verified.values()), "OCR title and collector number + local TCGdex"
    if queries:
        try:
            groups = await asyncio.wait_for(asyncio.gather(*(live_candidates(q) for q in queries)), timeout=7)
        except asyncio.TimeoutError:
            groups = []
        for rows in groups:
            for row in rows:
                if row.get("match_basis") == "exact_number":
                    verified[row["tcgdex_id"]] = row
        if verified:
            return list(verified.values()), "OCR title and collector number + live TCGdex"
    for line in titles:
        try:
            rows = await run_in_threadpool(catalog_candidates, line)
        except (OSError, sqlite3.Error):
            break
        if rows:
            return [{**row, "match_basis": "name"} for row in rows], "OCR text + local TCGdex; confirm printing"
    try:
        groups = await asyncio.wait_for(asyncio.gather(*(live_candidates(t) for t in titles[:3])), timeout=12)
        for rows in groups:
            if rows:
                return rows[:6], "OCR name + live TCGdex; confirm printing"
    except asyncio.TimeoutError:
        pass
    return [], OCR_NO_MATCH

async def identify_card_candidates(front_data: bytes, hint: str = "", *, already_cropped=False, name_region=None) -> tuple[list[dict], str]:
    provided = hint.strip()
    # A number explicitly supplied by the user must never silently be replaced.
    if re.search(r"\b\d{1,4}\s*/\s*\d{1,4}\b", provided):
        try:
            matches = await run_in_threadpool(catalog_candidates, provided, limit=6)
        except (OSError, sqlite3.Error):
            matches = []
        if matches:
            return matches, "Local TCGdex card catalog — confirm exact printing"
        return await live_candidates(provided), "Live TCGdex collector lookup"
    if provided:
        try:
            matches = await run_in_threadpool(catalog_candidates, provided, limit=6)
        except (OSError, sqlite3.Error):
            matches = []
        if matches:
            return matches, "Local TCGdex catalog; confirm printing"
    if provided:
        return await live_candidates(provided), "Live TCGdex name lookup; confirm printing"
    return await _recognize_print(front_data, already_cropped, name_region)
