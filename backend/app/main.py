from __future__ import annotations

import hashlib
import base64
import io
import os
import re
import sqlite3
import time
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory
import cv2
import numpy as np
from starlette.concurrency import run_in_threadpool
from datetime import datetime, timezone
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx
import qrcode

from app.catalog import count as catalog_count
from app.edge_capture import EDGE_NAMES, holds_full_face, inspect_all
from app.grading import analyze_crops, crop_preview, encode_preview, _condition, _decode, _extract_card, rotate_image_bytes
from app.identification import OCR_NO_MATCH, identify_card_candidates
from app.pricing import get_prices
from app.manual_alignment import rectify

app = FastAPI(title="DeckFlow Demo API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_BYTES = 10 * 1024 * 1024

# DECKFLOW_REAL_DEMO_CATALOG_V1
CARD_PROFILES = {'charizard-ex-223': {'card_name': 'Charizard ex',
                      'set_name': 'Obsidian Flames',
                      'card_number': '223/197',
                      'variant': 'Special Illustration Rare',
                      'raw_market_price': 48.25,
                      'graded_market_price': 90.0},
 'pikachu-160': {'card_name': 'Pikachu',
                 'set_name': 'Crown Zenith',
                 'card_number': '160/159',
                 'variant': 'Secret Rare',
                 'raw_market_price': 14.8,
                 'graded_market_price': 38.0},
 'umbreon-vmax-215': {'card_name': 'Umbreon VMAX',
                      'set_name': 'Evolving Skies',
                      'card_number': '215/203',
                      'variant': 'Alternate Art Secret',
                      'raw_market_price': 1280.0,
                      'graded_market_price': 1850.0},
 'charizard-v-018': {'card_name': 'Charizard V',
                     'set_name': 'Crown Zenith',
                     'card_number': '018/159',
                     'variant': 'Rare V',
                     'raw_market_price': 0.0,
                     'graded_market_price': 0.0},
 'exeggcute-52': {'card_name': 'Exeggcute',
                  'set_name': 'Jungle',
                  'card_number': '52/64',
                  'variant': 'Common',
                  'raw_market_price': 0.0,
                  'graded_market_price': 0.0},
 'psyduck-33': {'card_name': 'Psyduck',
                'set_name': 'Boundaries Crossed',
                'card_number': '33/149',
                'variant': 'Common',
                'raw_market_price': 0.0,
                'graded_market_price': 0.0}}

# Fingerprints of the shipped sample photos, before any crop or rotation.
# Card labels/IDs from the client are not proof that its uploads are samples.
_SAMPLE_PRINTS = {
    (
        "8dc7600112654b93a580fc754fd7a504a57e1fd880535d0764aa15ae9905c07c",
        "94b7b20ab152789342d2b0f5680237fe696a886c40517b471fce245f10a60788",
    ): ("charizard-v-018", "swsh12.5", "018"),
    (
        "2e2d3f8c2d8c4642eb358a9ce4bb93b5dd2b7b2e1a7839148ccd46aaa91cf66a",
        "cfaa64a2add66cf98fa177f60c95a1aad6f62c83002cdf3f93f644adb7ae6ac8",
    ): ("exeggcute-52", "base2", "52"),
    (
        "d45aaf93f3671b361a8e5e978d35715d693b5d4f51b64a9dd52add70a554496e",
        "f71bc1a9dbc9b2ac8fe7bcd117fa066de7904457ac6783b9dff0a9a0725da0b0",
    ): ("psyduck-33", "bw7", "33"),
}


def _verified_sample(front: bytes, back: bytes) -> dict | None:
    identity = _SAMPLE_PRINTS.get((hashlib.sha256(front).hexdigest(), hashlib.sha256(back).hexdigest()))
    if identity is None:
        return None
    profile_id, set_id, number = identity
    card = CARD_PROFILES[profile_id]
    return {
        "card_name": card["card_name"],
        "set_name": card["set_name"],
        "card_number": card["card_number"],
        "variant": card["variant"],
        "tcgdex_id": f"en:{set_id}-{number}",
        "match_basis": "shipped_sample",
    }


def match_demo_catalog(hint: str) -> str | None:
    """Offline lookup of the built-in demo cards from text the employee typed.

    A typed collector number must match exactly; otherwise every word of the card
    name must be present. Anything looser could put the wrong card on a report.
    """
    text = re.sub(r"[^a-z0-9/ ]", " ", hint.lower())
    typed_number = re.search(r"\b\d{1,3}/\d{1,3}\b", text)
    words = text.split()
    for key, profile in CARD_PROFILES.items():
        if typed_number:
            if typed_number.group(0) == profile["card_number"]:
                return key
        elif all(word in words for word in profile["card_name"].lower().split()):
            return key
    return None


class Defect(BaseModel):
    category: str
    result: str
    severity: str


class Assessment(BaseModel):
    assessment_id: str
    created_at: str
    card_name: str
    set_name: str
    card_number: str
    variant: str
    estimated_grade: float
    grade_range: str
    confidence: float
    scores: dict[str, int]
    centering_ratios: dict[str, float]
    condition: str
    centering: str
    defects: list[Defect]
    raw_market_price: float
    graded_market_price: float
    recommendation: str
    selling_window: str
    pricing_source: str
    identification_mode: str
    is_official_grade: bool
    processing_ms: int
    front_preview: str
    back_preview: str
    crop_status: str
    card_candidates: list[dict] = []
    scan_frames: dict[str, list[dict]] | None = None
    measurements: dict[str, float] | None = None
    repeat_stabilized: bool = False
    edge_review: dict[str, dict] | None = None


class CropResult(BaseModel):
    preview: str
    boundary_detected: bool


class MobileSession(BaseModel):
    session_id: str
    upload_url: str
    qr_data_url: str | None = None
    status: str
    front_received: bool
    back_received: bool
    front_preview: str | None = None
    back_preview: str | None = None
    upload_count: int = 0
    video_count: int = 0


class CandidatePriceRequest(BaseModel):
    card_name: str
    set_name: str
    card_number: str
    variant: str
    justtcg_id: str | None = None
    tcgdex_id: str | None = None
    image_url: str | None = None
    estimated_grade: float
    condition: str


ASSESSMENT_HISTORY: list[Assessment] = []
REPEAT_REPORTS: dict[tuple, Assessment] = {}
RECENT_SCANS: list[tuple] = []


def visual_signature(image):
    gray = cv2.resize(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), (80, 112), interpolation=cv2.INTER_AREA).astype(np.float32)
    # Discard global exposure changes, not localized wear patterns.
    return (gray - np.mean(gray)) / max(20., float(np.std(gray)))


def _near_identical(a, b):
    delta = np.abs(a-b)
    blocks = delta.reshape(14, 8, 10, 8).mean(axis=(1, 3))
    return float(delta.mean()) <= .065 and float(blocks.max()) <= .24


def smooth_repeat(key, front, back, vision):
    grade = vision.grade
    geometry = ("Centering", "Corners", "Edges")
    measurements = getattr(vision, "measurements", None) or {}
    # Never carry a grade forward if either face is unreadable or a scratch is
    # suspected. A catalog ID alone cannot identify the physical copy.
    if (not key or vision.scores.get("Photo quality", 0) < 75
            or not measurements.get("surface_evaluable")
            or measurements.get("surface_scratch_penalty") != 0
            or any(k not in vision.scores for k in geometry)):
        # This scan breaks the clean sequence. A later clean-looking scan
        # must establish a fresh baseline instead of reusing an old one.
        RECENT_SCANS[:] = [entry for entry in RECENT_SCANS if entry[0] != key]
        return grade
    pair = (visual_signature(front), visual_signature(back))
    scores = tuple(vision.scores[k] for k in geometry)
    previous = next((row for row in reversed(RECENT_SCANS) if row[0] == key), None)
    # Stabilize borderline increases only. Never undo a new downgrade.
    if (previous and grade == previous[3] + .5
            and max(abs(a-b) for a,b in zip(scores,previous[2])) <= 3
            and all(_near_identical(a,b) for a,b in zip(pair,previous[1]))):
        return previous[3]
    RECENT_SCANS[:] = [entry for entry in RECENT_SCANS if entry[0] != key]
    RECENT_SCANS.append((key, pair, scores, grade))
    del RECENT_SCANS[:-32]
    return grade
MOBILE_SESSIONS: dict[str, dict] = {}


async def read_image(upload: UploadFile, side: str) -> bytes:
    if upload.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"The {side} file must be a JPG, PNG, or WEBP image.")
    data = await upload.read()
    if len(data) < 100:
        raise HTTPException(status_code=400, detail=f"The {side} image is empty or too small. Please capture it again.")
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=400, detail=f"The {side} image exceeds 10 MB.")
    return data


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "DeckFlow Demo API"}


@app.get("/api/public-url")
async def public_url() -> dict[str, str]:
    configured = os.getenv("DECKFLOW_PUBLIC_URL", "").strip().rstrip("/")
    if configured:
        return {"url": configured}
    try:
        async with httpx.AsyncClient(timeout=2.0, trust_env=False) as client:
            ready = await client.get("http://cloudflared:2000/ready")
            ready.raise_for_status()
            response = await client.get("http://cloudflared:2000/quicktunnel")
            response.raise_for_status()
            hostname = response.json().get("hostname", "").strip().lower()
        if re.fullmatch(r"[a-z0-9-]+\.trycloudflare\.com", hostname):
            return {"url": f"https://{hostname}"}
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        pass
    raise HTTPException(status_code=503, detail="Cloudflare is connecting or retrying. If it is rate-limited, recovery can take several minutes.", headers={"Retry-After": "10"})


@app.get("/api/catalog-status")
def catalog_status():
    return {"cards": catalog_count(), "source": "TCGdex SQLite cache", "ready": catalog_count()>0}


@app.get("/api/cards")
def supported_cards() -> list[dict]:
    return [{"id": key, **value} for key, value in CARD_PROFILES.items()]


@app.get("/api/assessments", response_model=list[Assessment])
def assessment_history() -> list[Assessment]:
    return list(reversed(ASSESSMENT_HISTORY[-20:]))


def _session_response(session: dict, include_qr: bool = False) -> MobileSession:
    return MobileSession(
        session_id=session["session_id"], upload_url=session["upload_url"],
        qr_data_url=session.get("qr_data_url") if include_qr else None,
        status="ready" if session.get("front") and session.get("back") else "waiting",
        front_received=bool(session.get("front")), back_received=bool(session.get("back")),
        front_preview=session.get("front_preview"), back_preview=session.get("back_preview"),
        upload_count=int(session.get("upload_count", 0)),
        video_count=int(session.get("video_count", 0)),
    )


@app.post("/api/mobile-sessions", response_model=MobileSession)
def create_mobile_session(public_base_url: Annotated[str, Form()]) -> MobileSession:
    base = public_base_url.strip().rstrip("/")
    if not base.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Enter a full laptop address beginning with http:// or https://.")
    session_id = uuid.uuid4().hex[:10]
    upload_url = f"{base}/?mobile_session={session_id}"
    qr = qrcode.make(upload_url)
    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")
    qr_data_url = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
    session = {"session_id": session_id, "upload_url": upload_url, "qr_data_url": qr_data_url, "created_at": time.time(), "upload_count": 0}
    MOBILE_SESSIONS[session_id] = session
    return _session_response(session, include_qr=True)


@app.get("/api/mobile-sessions/{session_id}", response_model=MobileSession)
def mobile_session_status(session_id: str) -> MobileSession:
    session = MOBILE_SESSIONS.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="This phone-upload session expired or does not exist.")
    return _session_response(session, include_qr=True)


@app.post("/api/mobile-sessions/{session_id}/upload", response_model=MobileSession)
async def upload_mobile_photos(
    session_id: str,
    front: Annotated[UploadFile, File(description="Card front")],
    back: Annotated[UploadFile, File(description="Card back")],
) -> MobileSession:
    session = MOBILE_SESSIONS.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="This phone-upload session expired or does not exist.")
    front_data = await read_image(front, "front")
    back_data = await read_image(back, "back")
    if front_data == back_data:
        raise HTTPException(status_code=422, detail="Use different photos for the front and back.")
    try:
        front_preview, _ = crop_preview(front_data)
        back_preview, _ = crop_preview(back_data, back=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    session.update({"front": front_data, "front_type": front.content_type, "back": back_data, "back_type": back.content_type, "front_preview": front_preview, "back_preview": back_preview, "upload_count": int(session.get("upload_count", 0)) + 1})
    return _session_response(session)


@app.get("/api/mobile-sessions/{session_id}/image/{side}")
def mobile_session_image(session_id: str, side: str) -> Response:
    session = MOBILE_SESSIONS.get(session_id)
    if not session or side not in {"front", "back"} or not session.get(side):
        raise HTTPException(status_code=404, detail="That uploaded card image is not available.")
    return Response(content=session[side], media_type=session.get(f"{side}_type") or "image/jpeg")


@app.post("/api/candidate-price")
async def candidate_price(selection: CandidatePriceRequest) -> dict:
    profile = selection.model_dump(exclude={"estimated_grade", "condition"})
    raw, graded, source = await get_prices({**profile, "condition": selection.condition}, selection.estimated_grade)
    return {**profile, "raw_market_price": raw, "graded_market_price": graded, "pricing_source": source}


@app.get("/api/card-lookup")
async def card_lookup(q: str, set_name: str = "") -> dict:
    from app.catalog import candidates, live_candidates
    if not 3 <= len(q.strip()) <= 100 or len(set_name) > 100:
        raise HTTPException(422, "Enter a card name and printed number.")
    def normalize(text):
        return " ".join(re.sub(r"[^a-z0-9 ]", " ", text.casefold()).split())
    try:
        rows = await run_in_threadpool(candidates, q.strip(), limit=50)
    except (OSError, sqlite3.Error):
        rows = []
    rows = [row for row in rows if not set_name or normalize(row["set_name"]) == normalize(set_name)]
    exact = [row for row in rows if row.get("match_basis") == "exact_number"]
    if not rows or (not exact and re.search(r"\d\s*/\s*\d", q)):
        rows = await live_candidates(q, set_name) or rows
    return {"matches": (exact or rows)[:12]}


@app.post("/api/crop", response_model=CropResult)
async def crop_card(
    image: Annotated[UploadFile, File(description="Photo containing one trading card")],
    rotation: Annotated[int, Form()] = 0,
    side: Annotated[str, Form()] = "front",
) -> CropResult:
    data = await read_image(image, "card")
    try:
        data = rotate_image_bytes(data, rotation)
        preview, found = crop_preview(data, back=side.lower() == "back", auto_orient=rotation % 4 == 0)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return CropResult(preview=preview, boundary_detected=found)


@app.post("/api/assessments", response_model=Assessment)
async def create_assessment(
    front: Annotated[UploadFile, File(description="Front image of a trading card")],
    back: Annotated[UploadFile, File(description="Back image of a trading card")],
    card_id: Annotated[str, Form()] = "charizard-ex-223",
    card_hint: Annotated[str, Form()] = "",
    set_hint: Annotated[str, Form()] = "",
    front_rotation: Annotated[int, Form()] = 0,
    back_rotation: Annotated[int, Form()] = 0,
    front_manual: Annotated[bool, Form()] = False,
    back_manual: Annotated[bool, Form()] = False,
    edge_left: Annotated[UploadFile | None, File()] = None,
    edge_right: Annotated[UploadFile | None, File()] = None,
    edge_top: Annotated[UploadFile | None, File()] = None,
    edge_bottom: Annotated[UploadFile | None, File()] = None,
    two_view: Annotated[bool, Form()] = False,
    front_alignment: Annotated[str, Form()] = "",
    back_alignment: Annotated[str, Form()] = "",
) -> Assessment:
    started = time.perf_counter()
    front_bytes = await read_image(front, "front")
    back_bytes = await read_image(back, "back")
    edge_uploads = dict(zip(EDGE_NAMES, (edge_left, edge_right, edge_top, edge_bottom)))
    guided = two_view or any(f is not None for f in edge_uploads.values())
    if guided and ((not two_view and not all(edge_uploads.values())) or front_manual or back_manual):
        raise HTTPException(422, "Use original face photos for guided scans. Legacy edge scans require all four edges; two-view scans do not.")
    edge_bytes = {side: await read_image(file, side + " edge") for side,file in edge_uploads.items() if file is not None}
    captures = (front_bytes, back_bytes, *edge_bytes.values())
    if guided and len(set(captures)) != len(captures):
        raise HTTPException(422, "Use a different capture for each face or edge of the same card.")
    sample = _verified_sample(front_bytes, back_bytes)
    if card_id not in CARD_PROFILES:
        raise HTTPException(status_code=400, detail="That demo fallback card is not supported.")
    try:
        front_bytes = rotate_image_bytes(front_bytes, front_rotation)
        back_bytes = rotate_image_bytes(back_bytes, back_rotation)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    hashes = b"".join(hashlib.sha256(part).digest() for part in captures)
    digest = hashlib.sha256(hashes+b"|".join(side.encode() for side in edge_bytes) + (b"|"+front_alignment.encode()+b"|"+back_alignment.encode() if front_alignment or back_alignment else b"")).hexdigest()
    repeat_key = (digest, card_id, card_hint, set_hint, front_rotation, back_rotation, front_manual, back_manual, two_view, front_alignment, back_alignment)
    if repeat_key in REPEAT_REPORTS:
        previous = REPEAT_REPORTS[repeat_key]
        updates = {}
        match = next((item for item in previous.card_candidates if item["card_name"] == previous.card_name
                      and item["card_number"] == previous.card_number and item["set_name"] == previous.set_name), None)
        if match and previous.raw_market_price <= 0:
            raw, graded, source = await get_prices(match, previous.estimated_grade)
            updates = dict(raw_market_price=raw, graded_market_price=graded, pricing_source=source)
        return previous.model_copy(update={**updates,
            "processing_ms": max(1, int((time.perf_counter() - started) * 1000)),
        })
    try:
        front_image = _decode(front_bytes)
        back_image = _decode(back_bytes)
        if front_bytes == back_bytes:
            raise HTTPException(status_code=422, detail="Use different photos for the front and back.")
        def confirmed_crop(image, manual, rotation, is_back=False):
            if manual:
                if image.shape[:2] != (840, 600):
                    raise ValueError("Manual crop must be 600 × 840 pixels.")
                return image, True
            corners = []
            card, found = _extract_card(image, back=is_back, auto_orient=rotation % 4 == 0,
                                        boundary=corners, original_pixels=True, strict_boundary=not sample)
            if guided and found:
                found = holds_full_face(image,corners)
            return card, found
        name_region = None
        if front_alignment:
            front_crop, name_region = rectify(front_image, front_alignment)
            front_found = True
        else:
            front_crop, front_found = confirmed_crop(front_image, front_manual, front_rotation)
        if back_alignment:
            back_crop, _ = rectify(back_image, back_alignment)
            back_found = True
        else:
            back_crop, back_found = confirmed_crop(back_image, back_manual, back_rotation, True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not front_found or not back_found:
        missing = "front and back" if not front_found and not back_found else "front" if not front_found else "back"
        raise HTTPException(
            status_code=422,
            detail=f"DeckFlow could not isolate the full {missing} card boundary. Use Adjust card corners / name on the saved photo, or retake on a plain dark surface with all edges visible.",
        )
    vision = await run_in_threadpool(analyze_crops, front_crop, back_crop, front_found, back_found)
    front_preview = encode_preview(front_crop)
    back_preview = encode_preview(back_crop)
    grade = vision.grade
    edge_review = None
    if edge_bytes:
        try:
            def measure_edges():
                return inspect_all({side:_decode(payload) for side,payload in edge_bytes.items()})
            edge_views, edge_penalty = await run_in_threadpool(measure_edges)
        except (ValueError,cv2.error) as exc:
            raise HTTPException(422, "An edge photo couldn't be decoded. Recapture it in the guided camera or use JPEG, PNG or WebP.") from exc
        edge_review = {side: {"status": "retake"} if value is None else {
            "status": "readable", "whitening_pct": round(value[0]*100,1), "possible_bow": bool(value[1] >= .006),
        } for side,value in edge_views.items()}
        vision.measurements = {**(vision.measurements or {}), "rim_deduction":round(edge_penalty,2)}
        grade = max(1., round((grade-edge_penalty)*2)/2)
        if edge_penalty or any(view["status"] != "readable" or view.get("possible_bow") for view in edge_review.values()):
            # Never let a clean prior capture override new edge evidence.
            edge_lock_ok = False
        else:
            edge_lock_ok = True
    else:
        edge_lock_ok = True
    # DeckFlow integrated identity resolution. Preserve the printed collector
    # number in user input; catalog denominators can differ from printed ones.
    from app.catalog import candidates as catalog_candidates
    import re as _match_re

    def _number(value):
        m = _match_re.search(r"(?<!\d)(\d{1,4})\s*/\s*(\d{1,4})(?!\d)", str(value or ""))
        return (int(m.group(1)), int(m.group(2))) if m else None

    def _name(value):
        value = _match_re.sub(r"\d{1,4}\s*/\s*\d{1,4}", " ", str(value or ""))
        return " ".join(_match_re.sub(r"[^a-z0-9 ]", " ", value.casefold()).split())

    requested_num = _number(card_hint)
    requested_name = _name(card_hint)
    requested_set = _name(set_hint)
    if sample:
        matches = [sample]
        identification_mode = "Verified built-in sample photos"
    else:
        try:
            matches = catalog_candidates(card_hint.strip(), limit=100) if card_hint.strip() else []
        except (OSError, ValueError, TypeError, sqlite3.Error):
            matches = []
        if not matches:
            ok, ocr_image = cv2.imencode(".png", front_crop)
            matches, identification_mode = await identify_card_candidates(
                ocr_image.tobytes() if ok else front_bytes, card_hint, already_cropped=ok,
                **({"name_region": name_region} if name_region is not None else {}))
        else:
            identification_mode = "Local TCGdex catalog: name and collector number"

    ranked = []
    seen = set()
    for item in matches:
        name, number = _name(item.get("card_name")), _number(item.get("card_number"))
        if not sample and requested_name and name != requested_name:
            continue
        if not sample and requested_num and (not number or number[0] != requested_num[0]):
            continue
        candidate_set = _name(item.get("set_name"))
        if not sample and requested_set and candidate_set != requested_set:
            continue
        key = item.get("tcgdex_id") or (name, candidate_set, number)
        if key in seen:
            continue
        seen.add(key)
        score = (100 if requested_set and requested_set == candidate_set else 0)
        score += 40 if requested_num and requested_num == number else 15 if requested_num else 0
        ranked.append((score, item))
    if not ranked and requested_name and requested_num:
        from app.catalog import live_candidates
        live = await live_candidates(card_hint, set_hint)
        ranked = [(100, item) for item in live]
        if ranked:
            identification_mode = "Live TCGdex catalog match"
    ranked.sort(key=lambda t: -t[0])
    candidate_profiles = [item for _, item in ranked]
    # Number-only or name-only ambiguities require a deliberate selection.
    if requested_num and any(item.get("match_basis") == "exact_number" for item in candidate_profiles):
        candidate_profiles = [item for item in candidate_profiles if item.get("match_basis") == "exact_number"]
    identified = sample or (candidate_profiles[0] if len(candidate_profiles) == 1 and (
        candidate_profiles[0].get("match_basis") == "exact_number" or (requested_name and requested_num and requested_set)
    ) else None)
    needs_confirmation = bool(candidate_profiles) and not identified
    stabilized = False
    if identified:
        if edge_lock_ok:
            grade = smooth_repeat(identified.get("tcgdex_id"), front_crop, back_crop, vision)
            stabilized = grade != vision.grade
        else:
            RECENT_SCANS[:] = [entry for entry in RECENT_SCANS if entry[0] != identified.get("tcgdex_id")]
        profile = {"raw_market_price": 0.0, "graded_market_price": 0.0, **identified}
        identification_mode += "; matched one printing"
        raw_price, graded_price, pricing_source = await get_prices(profile, grade)
    elif needs_confirmation:
        profile = {"card_name": (requested_name.title() or candidate_profiles[0]["card_name"]) + " (confirm printing)",
                   "set_name": "Multiple printings", "card_number": "Select below",
                   "variant": "Printing confirmation required"}
        raw_price, graded_price = 0.0, 0.0
        pricing_source = "Select the correct printing below to request a price"
        identification_mode = "Confirm the exact printing before requesting a price."
    else:
        profile = {"card_name": "Identification uncertain", "set_name": "Unknown",
                   "card_number": "Unknown", "variant": "No confident catalog match"}
        raw_price, graded_price = 0.0, 0.0
        pricing_source = "No verified catalog ID; market price unavailable"
        identification_mode = "Card not matched; retry with a name, number, and set"
    profile_data = {**profile, "raw_market_price": raw_price, "graded_market_price": graded_price}
    low = max(1, grade - 0.5)
    high = min(10, grade + 0.5)
    assessment = Assessment(
        assessment_id=f"DF-{digest[:10].upper()}",
        created_at=datetime.now(timezone.utc).isoformat(),
        **profile_data,
        estimated_grade=grade,
        grade_range=f"{low:g}-{high:g}",
        confidence=vision.confidence,
        scores=vision.scores,
        measurements=getattr(vision, "measurements", None),
        repeat_stabilized=stabilized,
        edge_review=edge_review,
        centering_ratios=vision.centering_ratios,
        condition=_condition(grade, vision.scores["Photo quality"]),
        centering=vision.centering,
        defects=[Defect(**item) for item in vision.defects],
        recommendation=f"{vision.notes} Consider professional grading after a manual inspection.",
        selling_window="No verified market trend available.",
        pricing_source=pricing_source,
        identification_mode=identification_mode,
        is_official_grade=False,
        processing_ms=max(1, int((time.perf_counter() - started) * 1000)),
        front_preview=front_preview,
        back_preview=back_preview,
        crop_status="Manual card alignment used" if front_alignment or back_alignment else "Both card boundaries detected" if front_found and back_found else "Fallback crop used; retake on a plain dark background for best accuracy",
        card_candidates=candidate_profiles,
    )
    ASSESSMENT_HISTORY.append(assessment)
    if len(REPEAT_REPORTS) >= 8:
        REPEAT_REPORTS.pop(next(iter(REPEAT_REPORTS)))
    REPEAT_REPORTS[repeat_key] = assessment
    return assessment


@app.post("/api/assessments/video", response_model=Assessment)
async def assess_video(
    front_video: Annotated[UploadFile, File()],
    back_video: Annotated[UploadFile, File()],
    card_hint: Annotated[str, Form()] = "",
    set_hint: Annotated[str, Form()] = "",
) -> Assessment:
    from app.video_processing import process_video

    started = time.perf_counter()
    suffixes = {"video/mp4": ".mp4", "video/quicktime": ".mov", "video/webm": ".webm"}
    with TemporaryDirectory(prefix="deckflow-video-") as folder:
        paths = []
        digests = []
        for side, upload in (("front", front_video), ("back", back_video)):
            suffix = suffixes.get(upload.content_type)
            if not suffix and upload.content_type in {None, "", "application/octet-stream", "video/x-quicktime"}:
                extension = Path(upload.filename or "").suffix.lower()
                suffix = extension if extension in suffixes.values() else None
            if not suffix:
                raise HTTPException(415, f"Use MP4, MOV, or WebM for the {side} clip.")
            limit = 30 * 1024 * 1024
            contents = await upload.read(limit + 1)
            if not contents or len(contents) > limit:
                raise HTTPException(422, f"The {side} clip must be nonempty and at most 30 MB.")
            path = Path(folder) / (side + suffix)
            await run_in_threadpool(path.write_bytes, contents)
            digests.append(hashlib.sha256(contents).digest())
            paths.append(path)
        if digests[0] == digests[1]:
            raise HTTPException(422, "Use separate front and back clips.")
        selected = []
        scan_frames = {"front": [], "back": []}
        for side, path in zip(("front", "back"), paths):
            try:
                frames = await run_in_threadpool(process_video, path, back=side == "back", evidence=scan_frames[side])
            except (ValueError, cv2.error) as exc:
                raise HTTPException(422, f"Could not process the {side} clip: {exc}") from exc
            ok, image = cv2.imencode(".png", frames[0])
            if not ok:
                raise HTTPException(422, f"Could not encode the {side} card frame.")
            selected.append(UploadFile(io.BytesIO(image.tobytes()), filename=f"{side}.png",
                                       headers={"content-type": "image/png"}))
    report = await create_assessment(*selected, card_hint=card_hint, set_hint=set_hint, front_manual=True, back_manual=True)
    return report.model_copy(update={
        "processing_ms": int((time.perf_counter() - started) * 1000),
        "crop_status": "Best full-card frame selected from each video",
        "scan_frames": scan_frames,
    })


@app.post("/api/mobile-sessions/{session_id}/video", response_model=MobileSession)
async def upload_mobile_video(session_id: str, front_video: Annotated[UploadFile, File()],
                              back_video: Annotated[UploadFile, File()],
                              card_hint: Annotated[str, Form()] = "") -> MobileSession:
    session = MOBILE_SESSIONS.get(session_id)
    if not session:
        raise HTTPException(404, "Phone link expired. Scan the current QR from the laptop.")
    report = await assess_video(front_video, back_video, card_hint=card_hint)
    session["video_report"] = report
    session["video_count"] = session.get("video_count", 0) + 1
    return _session_response(session)


@app.get("/api/mobile-sessions/{session_id}/video-report", response_model=Assessment)
def mobile_video_report(session_id: str) -> Assessment:
    report = MOBILE_SESSIONS.get(session_id, {}).get("video_report")
    if report is None:
        raise HTTPException(404, "No video assessment is ready.")
    return report


@app.post("/api/scan-outline")
async def scan_outline(frame: Annotated[UploadFile, File()], photo_side: Annotated[str | None, Form()] = None):
    limit = 350_000 if photo_side else 200_000
    payload = await frame.read(limit+1)
    if not payload or len(payload) > limit:
        raise HTTPException(413, "Live preview frame is too large.")
    def detect():
        from app.video_processing import scan_observation
        image = _decode(payload)
        result = scan_observation(image, original_pixels=bool(photo_side), outline_only_ok=True)
        if not result:
            return {"corners": [], "face": None}
        card, corners, face, *_ = result
        if photo_side:
            return {"corners": corners, "face": face,
                    "ready": face == photo_side and holds_full_face(image,corners)}
        from app.grading import encode_preview
        thumbnail = encode_preview(cv2.resize(card, (84, 117), interpolation=cv2.INTER_AREA)) if face != "unknown" else None
        return {"corners": corners, "face": face, "thumbnail": thumbnail}
    try:
        return await run_in_threadpool(detect)
    except (ValueError, cv2.error) as exc:
        raise HTTPException(422, "Could not read the live preview frame.") from exc


@app.post("/api/assessments/single-video", response_model=Assessment)
async def assess_single_video(video: Annotated[UploadFile, File()],
                              flip_seconds: Annotated[float | None, Form()] = None,
                              card_hint: Annotated[str, Form()] = "") -> Assessment:
    from app.video_processing import process_single_video
    types = {"video/mp4":".mp4", "video/quicktime":".mov", "video/webm":".webm"}
    suffix = types.get((video.content_type or "").split(";")[0].lower())
    if suffix is None and (video.content_type or "") in {"", "application/octet-stream", "video/x-quicktime"}:
        suffix = Path(video.filename or "").suffix.lower()
    if suffix not in types.values():
        raise HTTPException(415, "Use an MP4, MOV, or WebM clip.")
    limit = 60 * 1024 * 1024
    payload = await video.read(limit + 1)
    if not payload or len(payload) > limit:
        raise HTTPException(413, "Use one nonempty clip under 60 MB.")
    with TemporaryDirectory(prefix="deckflow-one-clip-") as folder:
        path = Path(folder) / ("capture" + suffix)
        await run_in_threadpool(path.write_bytes, payload)
        try:
            cards, evidence = await run_in_threadpool(process_single_video, path, flip_seconds)
        except (ValueError, cv2.error) as exc:
            raise HTTPException(422, str(exc)) from exc
    images = []
    for card in cards:
        ok, pixels = cv2.imencode(".png", card)
        if not ok:
            raise HTTPException(422, "Could not prepare the card image.")
        images.append(UploadFile(io.BytesIO(pixels.tobytes()), filename="scan.png",
                                 headers={"content-type":"image/png"}))
    report = await create_assessment(*images, card_hint=card_hint, front_manual=True, back_manual=True)
    return report.model_copy(update={"scan_frames":evidence,
                                     "crop_status":"Both faces sampled from one continuous clip"})


@app.post("/api/mobile-sessions/{session_id}/single-video", response_model=MobileSession)
async def upload_single_video(session_id: str, video: Annotated[UploadFile, File()],
                               flip_seconds: Annotated[float | None, Form()] = None,
                               card_hint: Annotated[str, Form()] = ""):
    session = MOBILE_SESSIONS.get(session_id)
    if not session:
        raise HTTPException(404, "Phone link expired. Scan the current QR from the laptop.")
    session["video_report"] = await assess_single_video(video, flip_seconds, card_hint)
    session["video_count"] = session.get("video_count", 0) + 1
    return _session_response(session)


@app.post("/api/mobile-sessions/{session_id}/guided-photos", response_model=MobileSession)
async def upload_guided_photos(session_id: str, front: Annotated[UploadFile, File()], back: Annotated[UploadFile, File()],
                               edge_left: Annotated[UploadFile | None, File()] = None, edge_right: Annotated[UploadFile | None, File()] = None,
                               edge_top: Annotated[UploadFile | None, File()] = None, edge_bottom: Annotated[UploadFile | None, File()] = None,
                               card_hint: Annotated[str, Form()] = "", two_view: Annotated[bool, Form()] = False,
                               front_alignment: Annotated[str, Form()] = "", back_alignment: Annotated[str, Form()] = ""):
    session = MOBILE_SESSIONS.get(session_id)
    if not session:
        raise HTTPException(404, "Phone link expired. Scan the current QR from the laptop.")
    session["video_report"] = await create_assessment(front, back, card_hint=card_hint, edge_left=edge_left,
                                                      edge_right=edge_right, edge_top=edge_top, edge_bottom=edge_bottom, two_view=two_view,
                                                      front_alignment=front_alignment, back_alignment=back_alignment)
    session["video_count"] = session.get("video_count", 0) + 1
    return _session_response(session)
