from __future__ import annotations

import hashlib
import base64
import io
import os
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx
import qrcode

from app.catalog import count as catalog_count
from app.grading import analyze_crops, crop_preview, encode_preview, _decode, _extract_card, rotate_image_bytes
from app.identification import OCR_NO_MATCH, identify_card_candidates
from app.pricing import get_prices

#new
import tempfile
import cv2

from pathlib import Path
from starlette.datastructures import Headers
from starlette.concurrency import run_in_threadpool
from app.video_processing import process_video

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

ALLOWED_VIDEO_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/webm"
}

MAX_VIDEO_BYTES = 30 * 1024 * 1024

import hashlib
import base64
import io
import os
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx
import qrcode

from app.catalog import count as catalog_count
from app.grading import analyze_crops, crop_preview, encode_preview, _decode, _extract_card, rotate_image_bytes
from app.identification import OCR_NO_MATCH, identify_card_candidates
from app.pricing import get_prices

#new
import tempfile
import cv2

from pathlib import Path
from starlette.datastructures import Headers
from starlette.concurrency import run_in_threadpool
from app.video_processing import process_video
# NEW: Video and 3D grading
from app.grading import analyze_video_frames
from app.identification import identify_video_candidates
from app.reconstruction import build_card_model
from app.defect_mapping import map_defects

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

ALLOWED_VIDEO_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/webm"
}

MAX_VIDEO_BYTES = 30 * 1024 * 1024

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
    # NEW: Video and 3D grading
    scan_type: str = "photo"
    frames_analyzed: int = 0
    card_model: dict | None = None
    defect_regions: list[dict] = []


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
    # NEW: Video and 3D grading
    scan_type: str = "photo"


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
MOBILE_SESSIONS: dict[str, dict] = {}


async def read_image(upload: UploadFile, side: str) -> bytes:
    if upload.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"The {side} file must be a JPG, PNG, or WEBP image."
        )

    # NEW: Video and 3D grading — bound image reads as well.
    data = await upload.read(MAX_BYTES + 1)

    if len(data) < 100:
        raise HTTPException(
            status_code=400,
            detail=f"The {side} image is empty or too small. Please capture it again."
        )

    if len(data) > MAX_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"The {side} image exceeds 10 MB."
        )

    return data
async def read_video(upload: UploadFile, side: str):
    if upload.content_type not in ALLOWED_VIDEO_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"The {side} video must be MP4, MOV or WEBM."
        )

    data = await upload.read(MAX_VIDEO_BYTES + 1)

    if not data:
        raise HTTPException(
            status_code=400,
            detail=f"The {side} video is empty."
        )

    if len(data) > MAX_VIDEO_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"The {side} video exceeds 30 MB."
        )

    return data

@app.post("/api/assessments/video", response_model=Assessment)
async def create_video_assessment(
    front_video: Annotated[UploadFile, File()],
    back_video: Annotated[UploadFile, File()],
    card_hint: Annotated[str, Form()] = "",
    set_hint: Annotated[str, Form()] = "",
):
    front_data = await read_video(front_video, "front")
    back_data = await read_video(back_video, "back")

    if front_data == back_data:
        raise HTTPException(
            status_code=422,
            detail="Record separate front and back videos."
        )

    try:
        with tempfile.TemporaryDirectory() as directory:

            # NEW: Video and 3D grading — preserve safe format suffixes.
            suffixes = {"video/mp4": ".mp4", "video/quicktime": ".mov", "video/webm": ".webm"}
            front_path = Path(directory) / ("front" + suffixes[front_video.content_type])
            back_path = Path(directory) / ("back" + suffixes[back_video.content_type])

            front_path.write_bytes(front_data)
            back_path.write_bytes(back_data)

            front_frames = await run_in_threadpool(
                process_video,
                front_path
            )

            back_frames = await run_in_threadpool(
                process_video,
                back_path,
                back=True
            )

            front_image = front_frames[0]
            back_image = back_frames[0]

            front_ok, front_encoded = cv2.imencode(
                ".png", front_image
            )

            back_ok, back_encoded = cv2.imencode(
                ".png", back_image
            )

            if not front_ok or not back_ok:
                raise ValueError("Could not encode card frames")

    except (ValueError, cv2.error) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc

    front_upload = UploadFile(
        file=io.BytesIO(front_encoded.tobytes()),
        filename="front.png",
        headers=Headers({"content-type": "image/png"})
    )

    back_upload = UploadFile(
        file=io.BytesIO(back_encoded.tobytes()),
        filename="back.png",
        headers=Headers({"content-type": "image/png"})
    )

    # NEW: Video and 3D grading — use all selected frames.
    return await _create_assessment(
        video_frames=(front_frames, back_frames),
        front=front_upload,
        back=back_upload,
        card_hint=card_hint,
        set_hint=set_hint,
        front_manual=True,
        back_manual=True
    )

@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "DeckFlow Demo API"}


@app.get("/api/public-url")
async def public_url() -> dict[str, str]:
    configured = os.getenv("DECKFLOW_PUBLIC_URL", "").strip().rstrip("/")
    if configured:
        return {"url": configured}
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get("http://cloudflared:2000/quicktunnel")
            response.raise_for_status()
            hostname = response.json().get("hostname", "").strip()
        if hostname:
            return {"url": f"https://{hostname}"}
    except (httpx.HTTPError, ValueError, TypeError):
        pass
    raise HTTPException(status_code=503, detail="The secure phone link is still starting.")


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
        # NEW: Video and 3D grading — recognize completed video sessions.
        status="ready" if session.get("video_result") or (session.get("front") and session.get("back")) else "waiting",
        # NEW: Video and 3D grading
        scan_type="video" if session.get("video_result") else "photo",
        front_received=bool(session.get("front") or session.get("video_result")), back_received=bool(session.get("back") or session.get("video_result")),
        front_preview=session.get("front_preview"), back_preview=session.get("back_preview"),
        upload_count=int(session.get("upload_count", 0)),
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
    # NEW: Video and 3D grading — clear previous video when receiving photos.
    session.pop("video_result", None)
    session.update({"front": front_data, "front_type": front.content_type, "back": back_data, "back_type": back.content_type, "front_preview": front_preview, "back_preview": back_preview, "upload_count": int(session.get("upload_count", 0)) + 1})
    return _session_response(session)


# NEW: Video and 3D grading — phone upload and result retrieval.
@app.post("/api/mobile-sessions/{session_id}/video", response_model=MobileSession)
async def mobile_video(session_id: str, front_video: Annotated[UploadFile, File()],
                       back_video: Annotated[UploadFile, File()],
                       card_hint: Annotated[str, Form()] = "", set_hint: Annotated[str, Form()] = ""):
    session = MOBILE_SESSIONS.get(session_id)
    if not session:
        raise HTTPException(404, "Phone session not found")
    result = await create_video_assessment(front_video, back_video, card_hint, set_hint)
    session.update(video_result=result, front_preview=result.front_preview,
                   back_preview=result.back_preview, upload_count=session.get("upload_count", 0) + 1)
    session.pop("front", None)
    session.pop("back", None)
    return _session_response(session)


@app.get("/api/mobile-sessions/{session_id}/video-result", response_model=Assessment)
def mobile_video_result(session_id: str):
    session = MOBILE_SESSIONS.get(session_id)
    if not session or not session.get("video_result"):
        raise HTTPException(404, "Video assessment not available")
    return session["video_result"]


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
) -> Assessment:
    # NEW: Video and 3D grading — keep existing public photo route unchanged.
    return await _create_assessment(front, back, card_id, card_hint, set_hint,
                                    front_rotation, back_rotation, front_manual, back_manual)


# NEW: Video and 3D grading — shared internal assessment implementation.
async def _create_assessment(
    front: Annotated[UploadFile, File(description="Front image of a trading card")],
    back: Annotated[UploadFile, File(description="Back image of a trading card")],
    card_id: Annotated[str, Form()] = "charizard-ex-223",
    card_hint: Annotated[str, Form()] = "",
    set_hint: Annotated[str, Form()] = "",
    front_rotation: Annotated[int, Form()] = 0,
    back_rotation: Annotated[int, Form()] = 0,
    front_manual: Annotated[bool, Form()] = False,
    back_manual: Annotated[bool, Form()] = False,
    video_frames=None,
) -> Assessment:
    started = time.perf_counter()
    front_bytes = await read_image(front, "front")
    back_bytes = await read_image(back, "back")
    if card_id not in CARD_PROFILES:
        raise HTTPException(status_code=400, detail="That demo fallback card is not supported.")
    try:
        front_bytes = rotate_image_bytes(front_bytes, front_rotation)
        back_bytes = rotate_image_bytes(back_bytes, back_rotation)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    digest = hashlib.sha256(front_bytes + back_bytes).hexdigest()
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
            return _extract_card(image, back=is_back, auto_orient=rotation % 4 == 0)
        front_crop, front_found = confirmed_crop(front_image, front_manual, front_rotation)
        back_crop, back_found = confirmed_crop(back_image, back_manual, back_rotation, True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not front_found or not back_found:
        missing = "front and back" if not front_found and not back_found else "front" if not front_found else "back"
        raise HTTPException(
            status_code=422,
            detail=f"DeckFlow could not isolate the full {missing} card boundary. Lay the card flat on a plain dark surface, keep every edge visible, and scan again.",
        )
    # NEW: Video and 3D grading
    if video_frames:
        vision = await run_in_threadpool(analyze_video_frames, *video_frames)
    else:
        vision = analyze_crops(front_crop, back_crop, front_found, back_found)
    front_preview = encode_preview(front_crop)
    back_preview = encode_preview(back_crop)
    grade = vision.grade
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
    # Only use the set label when the frontend explicitly chose a demo photo.
    try:
        matches = catalog_candidates(card_hint.strip(), limit=100) if card_hint.strip() else []
    except (OSError, ValueError, TypeError):
        matches = []
    if not matches:
        # NEW: Video and 3D grading
        if video_frames:
            matches, identification_mode = await identify_video_candidates(video_frames[0], card_hint)
        else:
            matches, identification_mode = await identify_card_candidates(front_bytes, card_hint)
    else:
        identification_mode = "Local TCGdex catalog: name and collector number"

    ranked = []
    seen = set()
    for item in matches:
        name, number = _name(item.get("card_name")), _number(item.get("card_number"))
        if requested_name and name != requested_name:
            continue
        if requested_num and (not number or number[0] != requested_num[0]):
            continue
        candidate_set = _name(item.get("set_name"))
        if requested_set and candidate_set != requested_set:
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
    identified = candidate_profiles[0] if len(candidate_profiles) == 1 else None
    needs_confirmation = len(candidate_profiles) > 1
    if identified:
        profile = {"raw_market_price": 0.0, "graded_market_price": 0.0, **identified}
        # NEW: Video and 3D grading — retain provenance for OCR matches.
        if not video_frames:
            identification_mode = "Local catalog exact name, collector prefix and printing" 
        raw_price, graded_price, pricing_source = await get_prices(profile, grade)
    elif needs_confirmation:
        profile = {"card_name": requested_name.title() + " (confirm printing)",
                   "set_name": "Multiple printings", "card_number": "Select below",
                   "variant": "Printing confirmation required"}
        raw_price, graded_price = 0.0, 0.0
        pricing_source = "Select the correct printing below to request a price"
        identification_mode = "Multiple plausible printings; choose the set from candidates"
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
        centering_ratios=vision.centering_ratios,
        condition=vision.condition,
        centering=vision.centering,
        defects=[Defect(**item) for item in vision.defects],
        recommendation=f"{vision.notes} Consider professional grading after a manual inspection.",
        selling_window="No verified market trend available.",
        pricing_source=pricing_source,
        identification_mode=identification_mode + "; grade calculated from uploaded image pixels",
        is_official_grade=False,
        processing_ms=max(1, int((time.perf_counter() - started) * 1000)),
        front_preview=front_preview,
        back_preview=back_preview,
        crop_status="Both card boundaries detected" if front_found and back_found else "Fallback crop used; retake on a plain dark background for best accuracy",
        card_candidates=candidate_profiles,
    )
    # NEW: Video and 3D grading — attach scan textures and candidate regions.
    if video_frames:
        assessment.scan_type = "video"
        assessment.frames_analyzed = sum(map(len, video_frames))
        assessment.card_model = build_card_model(front_crop, back_crop)
        assessment.defect_regions = map_defects(video_frames[1])
        assessment.identification_mode = identification_mode + "; experimental multi-frame grade"
    ASSESSMENT_HISTORY.append(assessment)
    return assessment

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
MOBILE_SESSIONS: dict[str, dict] = {}


async def read_image(upload: UploadFile, side: str) -> bytes:
    if upload.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"The {side} file must be a JPG, PNG, or WEBP image."
        )

    data = await upload.read()

    if len(data) < 100:
        raise HTTPException(
            status_code=400,
            detail=f"The {side} image is empty or too small. Please capture it again."
        )

    if len(data) > MAX_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"The {side} image exceeds 10 MB."
        )

    return data
async def read_video(upload: UploadFile, side: str):
    if upload.content_type not in ALLOWED_VIDEO_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"The {side} video must be MP4, MOV or WEBM."
        )

    data = await upload.read(MAX_VIDEO_BYTES + 1)

    if not data:
        raise HTTPException(
            status_code=400,
            detail=f"The {side} video is empty."
        )

    if len(data) > MAX_VIDEO_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"The {side} video exceeds 30 MB."
        )

    return data

@app.post("/api/assessments/video", response_model=Assessment)
async def create_video_assessment(
    front_video: Annotated[UploadFile, File()],
    back_video: Annotated[UploadFile, File()],
    card_hint: Annotated[str, Form()] = "",
    set_hint: Annotated[str, Form()] = "",
):
    front_data = await read_video(front_video, "front")
    back_data = await read_video(back_video, "back")

    if front_data == back_data:
        raise HTTPException(
            status_code=422,
            detail="Record separate front and back videos."
        )

    try:
        with tempfile.TemporaryDirectory() as directory:

            front_path = Path(directory) / "front_video"
            back_path = Path(directory) / "back_video"

            front_path.write_bytes(front_data)
            back_path.write_bytes(back_data)

            front_frames = await run_in_threadpool(
                process_video,
                front_path
            )

            back_frames = await run_in_threadpool(
                process_video,
                back_path,
                back=True
            )

            front_image = front_frames[0]
            back_image = back_frames[0]

            front_ok, front_encoded = cv2.imencode(
                ".png", front_image
            )

            back_ok, back_encoded = cv2.imencode(
                ".png", back_image
            )

            if not front_ok or not back_ok:
                raise ValueError("Could not encode card frames")

    except (ValueError, cv2.error) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc

    front_upload = UploadFile(
        file=io.BytesIO(front_encoded.tobytes()),
        filename="front.png",
        headers=Headers({"content-type": "image/png"})
    )

    back_upload = UploadFile(
        file=io.BytesIO(back_encoded.tobytes()),
        filename="back.png",
        headers=Headers({"content-type": "image/png"})
    )

    return await create_assessment(
        front=front_upload,
        back=back_upload,
        card_hint=card_hint,
        set_hint=set_hint,
        front_manual=True,
        back_manual=True
    )

@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "DeckFlow Demo API"}


@app.get("/api/public-url")
async def public_url() -> dict[str, str]:
    configured = os.getenv("DECKFLOW_PUBLIC_URL", "").strip().rstrip("/")
    if configured:
        return {"url": configured}
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get("http://cloudflared:2000/quicktunnel")
            response.raise_for_status()
            hostname = response.json().get("hostname", "").strip()
        if hostname:
            return {"url": f"https://{hostname}"}
    except (httpx.HTTPError, ValueError, TypeError):
        pass
    raise HTTPException(status_code=503, detail="The secure phone link is still starting.")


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
) -> Assessment:
    started = time.perf_counter()
    front_bytes = await read_image(front, "front")
    back_bytes = await read_image(back, "back")
    if card_id not in CARD_PROFILES:
        raise HTTPException(status_code=400, detail="That demo fallback card is not supported.")
    try:
        front_bytes = rotate_image_bytes(front_bytes, front_rotation)
        back_bytes = rotate_image_bytes(back_bytes, back_rotation)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    digest = hashlib.sha256(front_bytes + back_bytes).hexdigest()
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
            return _extract_card(image, back=is_back, auto_orient=rotation % 4 == 0)
        front_crop, front_found = confirmed_crop(front_image, front_manual, front_rotation)
        back_crop, back_found = confirmed_crop(back_image, back_manual, back_rotation, True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not front_found or not back_found:
        missing = "front and back" if not front_found and not back_found else "front" if not front_found else "back"
        raise HTTPException(
            status_code=422,
            detail=f"DeckFlow could not isolate the full {missing} card boundary. Lay the card flat on a plain dark surface, keep every edge visible, and scan again.",
        )
    vision = analyze_crops(front_crop, back_crop, front_found, back_found)
    front_preview = encode_preview(front_crop)
    back_preview = encode_preview(back_crop)
    grade = vision.grade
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
    # Only use the set label when the frontend explicitly chose a demo photo.
    try:
        matches = catalog_candidates(card_hint.strip(), limit=100) if card_hint.strip() else []
    except (OSError, ValueError, TypeError):
        matches = []
    if not matches:
        matches, identification_mode = await identify_card_candidates(front_bytes, card_hint)
    else:
        identification_mode = "Local TCGdex catalog: name and collector number"

    ranked = []
    seen = set()
    for item in matches:
        name, number = _name(item.get("card_name")), _number(item.get("card_number"))
        if requested_name and name != requested_name:
            continue
        if requested_num and (not number or number[0] != requested_num[0]):
            continue
        candidate_set = _name(item.get("set_name"))
        if requested_set and candidate_set != requested_set:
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
    identified = candidate_profiles[0] if len(candidate_profiles) == 1 else None
    needs_confirmation = len(candidate_profiles) > 1
    if identified:
        profile = {"raw_market_price": 0.0, "graded_market_price": 0.0, **identified}
        identification_mode = "Local catalog exact name, collector prefix and printing" 
        raw_price, graded_price, pricing_source = await get_prices(profile, grade)
    elif needs_confirmation:
        profile = {"card_name": requested_name.title() + " (confirm printing)",
                   "set_name": "Multiple printings", "card_number": "Select below",
                   "variant": "Printing confirmation required"}
        raw_price, graded_price = 0.0, 0.0
        pricing_source = "Select the correct printing below to request a price"
        identification_mode = "Multiple plausible printings; choose the set from candidates"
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
        centering_ratios=vision.centering_ratios,
        condition=vision.condition,
        centering=vision.centering,
        defects=[Defect(**item) for item in vision.defects],
        recommendation=f"{vision.notes} Consider professional grading after a manual inspection.",
        selling_window="No verified market trend available.",
        pricing_source=pricing_source,
        identification_mode=identification_mode + "; grade calculated from uploaded image pixels",
        is_official_grade=False,
        processing_ms=max(1, int((time.perf_counter() - started) * 1000)),
        front_preview=front_preview,
        back_preview=back_preview,
        crop_status="Both card boundaries detected" if front_found and back_found else "Fallback crop used; retake on a plain dark background for best accuracy",
        card_candidates=candidate_profiles,
    )
    ASSESSMENT_HISTORY.append(assessment)
    return assessment
