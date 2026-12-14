from __future__ import annotations

import base64
import io
from dataclasses import dataclass

import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageOps


@dataclass
class GradeResult:
    grade: float
    confidence: float
    centering: str
    defects: list[dict[str, str]]
    condition: str
    notes: str
    scores: dict[str, int]
    centering_ratios: dict[str, float]
    measurements: dict[str, float] | None = None


def _damage_metrics(card: np.ndarray) -> tuple[float, float]:
    """Return edge whitening and corner damage ratios.

    These are deliberately conservative image heuristics for a classroom
    pre-grade. They work best with a tightly framed card on a dark background.
    """
    gray = cv2.cvtColor(card, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(card, cv2.COLOR_BGR2HSV)
    height, width = gray.shape

    # Compare the outer edge with the nearby inner edge. Damage on Pokemon card
    # backs commonly exposes bright, low-saturation paper along the blue border.
    edge = max(8, int(min(height, width) * .025))
    inner = edge * 3
    outer_mask = np.zeros_like(gray, dtype=bool)
    outer_mask[:edge, :] = True
    outer_mask[-edge:, :] = True
    outer_mask[:, :edge] = True
    outer_mask[:, -edge:] = True
    inner_mask = np.zeros_like(gray, dtype=bool)
    inner_mask[edge:inner, edge:-edge] = True
    inner_mask[-inner:-edge, edge:-edge] = True
    inner_mask[edge:-edge, edge:inner] = True
    inner_mask[edge:-edge, -inner:-edge] = True
    paper_like = (hsv[:, :, 1] < 75) & (hsv[:, :, 2] > 155)
    outer_white = float(np.mean(paper_like[outer_mask]))
    inner_white = float(np.mean(paper_like[inner_mask]))
    edge_whitening = max(0.0, outer_white - inner_white * .55)

    # A damaged corner is often much brighter or darker than the surrounding
    # border. Compare every corner with a nearby edge reference.
    patch = max(30, int(min(height, width) * .09))
    corners = [gray[:patch, :patch], gray[:patch, -patch:], gray[-patch:, :patch], gray[-patch:, -patch:]]
    refs = [
        gray[:patch, patch:patch * 2], gray[:patch, -patch * 2:-patch],
        gray[-patch:, patch:patch * 2], gray[-patch:, -patch * 2:-patch],
    ]
    corner_delta = np.array([abs(float(np.mean(c)) - float(np.mean(r))) for c, r in zip(corners, refs)])
    corner_damage = float(np.mean(np.clip((corner_delta - 8.0) / 55.0, 0.0, 1.0)))

    return edge_whitening, corner_damage


def _surface_evidence(card: np.ndarray, boundary_found: bool) -> tuple[float, int] | None:
    """OpenCV ridge heuristic; returns deduction and candidate count, or unassessable.

    A thin line must be consistently brighter/darker than *both* flanks.
    This rejects ordinary one-sided artwork transitions and broad glare.
    A printed line with the same optical appearance can still fool it.
    """
    if not boundary_found or min(card.shape[:2]) < 240:
        return None
    # Normalize spatial scale. Work inside the card so printed border rules,
    # sleeves and crop artifacts don't create candidates at the outline.
    scale = 480 / min(card.shape[:2])
    resized = cv2.resize(card, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    h, w = resized.shape[:2]
    margin = round(min(h, w) * .075)
    interior = resized[margin:-margin, margin:-margin]
    gray = cv2.cvtColor(interior, cv2.COLOR_BGR2GRAY)
    if (cv2.Laplacian(gray, cv2.CV_64F).var() < 23 or
            np.mean(gray >= 249) > .15 or np.mean(gray < 18) > .40):
        return None
    gray = cv2.GaussianBlur(gray, (3, 3), .6)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    signal = np.maximum(cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, kernel),
                        cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel))
    mask = (signal >= 24).astype(np.uint8) * 255
    span = min(gray.shape)
    lines = cv2.HoughLinesP(mask, 1, np.pi / 360, threshold=52,
                            minLineLength=round(span * .20), maxLineGap=12)
    if lines is None:
        return 0., 0
    candidates = []
    gray = gray.astype(np.float32)
    chroma = interior.max(axis=2).astype(np.float32) - interior.min(axis=2)
    for x1, y1, x2, y2 in lines[:, 0, :]:
        start = np.array([x1, y1], dtype=np.float32)
        end = np.array([x2, y2], dtype=np.float32)
        direction = end - start
        length = float(np.linalg.norm(direction))
        angle = float(abs(np.degrees(np.arctan2(direction[1], direction[0]))) % 90)
        # Printed layouts have long row/column separators. Prefer oblique
        # defects over those known false positives, at the cost of recall.
        if not (9 < angle < 81) or length < span * .20:
            continue
        normal = np.array([-direction[1], direction[0]], dtype=np.float32) / length
        points = start + np.linspace(.08, .92, 60, dtype=np.float32)[:, None] * direction

        def sample(img, offsets):
            coords = points[None, :, :] + np.asarray(offsets, dtype=np.float32)[:, None, None] * normal
            return cv2.remap(img, coords[:, :, 0], coords[:, :, 1], cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_REPLICATE)

        core = sample(gray, [-3, -2, -1, 0, 1, 2, 3])
        left = sample(gray, [-14, -10, -8]).mean(axis=0)
        right = sample(gray, [8, 10, 14]).mean(axis=0)
        # A line that simply separates differently colored fields is artwork
        # contrast, not thin displaced material. Don't count clipped glare.
        comparable = np.abs(left - right) < 24
        s = sample(chroma, [-3, -2, -1, 0, 1, 2, 3])
        columns = np.arange(core.shape[1])
        bright = (np.argmax(core, axis=0), columns)
        dark = (np.argmin(core, axis=0), columns)
        bright_ridge = core[bright] - np.maximum(left, right)
        dark_ridge = np.minimum(left, right) - core[dark]
        for ridge, color in ((bright_ridge, s[bright]), (dark_ridge, s[dark])):
            supports = (ridge >= 26) & comparable & (color <= 46)
            coverage = float(np.mean(supports))
            if coverage >= .77 and all(np.mean(part) >= .60 for part in np.split(supports, 5)):
                score = min(1.30, .40 + .95 * min(length / span, 1) * coverage)
                candidates.append((score, start, end, normal))
                break

    # Hough tends to return a number of nearly overlapping lines for one mark.
    unique = []
    for score, start, end, normal in sorted(candidates, key=lambda row: row[0], reverse=True):
        if any(abs(float(normal @ n)) > .98 and max(abs(float((a-start) @ normal)), abs(float((b-start) @ normal))) < 14
               for _, a, b, n in unique):
            continue
        unique.append((score, start, end, normal))
        if len(unique) == 3:
            break
    return min(2.8, sum(row[0] for row in unique)), len(unique)


def _decode(data: bytes) -> np.ndarray:
    try:
        # Phone/webcam JPEGs commonly store rotation in EXIF. OpenCV ignores it.
        pil = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
        image = cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)
    except Exception:
        image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None or min(image.shape[:2]) < 180:
        raise ValueError("The image could not be read or is too small. Retake it in JPG, PNG, or WEBP format.")
    return image


def crop_preview(data: bytes, *, back: bool = False, auto_orient: bool = True) -> tuple[str, bool]:
    """Never display the center of an uncertain capture as the whole card."""
    source = _decode(data)
    card, found = _extract_card(source, back=back, auto_orient=auto_orient, original_pixels=True, strict_boundary=True)
    if not found:
        scale = min(1., 960/max(source.shape[:2]))
        card = cv2.resize(source, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else source
    return encode_preview(card), found


def encode_preview(card: np.ndarray) -> str:
    ok, encoded = cv2.imencode(".jpg", card, [cv2.IMWRITE_JPEG_QUALITY, 92])
    if not ok:
        raise ValueError("The cropped card preview could not be created.")
    return "data:image/jpeg;base64," + base64.b64encode(encoded.tobytes()).decode("ascii")


def rotate_image_bytes(data: bytes, quarter_turns: int) -> bytes:
    image = _decode(data)
    turns = quarter_turns % 4
    if turns == 1:
        image = cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)
    elif turns == 2:
        image = cv2.rotate(image, cv2.ROTATE_180)
    elif turns == 3:
        image = cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
    ok, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 95])
    if not ok:
        raise ValueError("The rotated card image could not be created.")
    return encoded.tobytes()


def _order(points: np.ndarray) -> np.ndarray:
    points = points.reshape(4, 2).astype("float32")
    total = points.sum(axis=1)
    diff = np.diff(points, axis=1).ravel()
    return np.array([points[np.argmin(total)], points[np.argmin(diff)], points[np.argmax(total)], points[np.argmax(diff)]], dtype="float32")


def _ocr_orientation_score(image: np.ndarray) -> float:
    """Higher when Tesseract sees readable upright words/numbers."""
    height, width = image.shape[:2]
    scale = min(1.0, 700 / max(height, width))
    work = cv2.resize(image, None, fx=scale, fy=scale) if scale < 1 else image
    gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY)
    try:
        data = pytesseract.image_to_data(gray, config="--psm 11", output_type=pytesseract.Output.DICT)
        return sum(max(0.0, float(conf)) for text, conf in zip(data["text"], data["conf"]) if len(text.strip()) >= 2)
    except (ValueError, TypeError, pytesseract.TesseractError):
        return 0.0


def _back_orientation_score(image: np.ndarray) -> float:
    """Detect upright Pokemon card back via printed logo OCR, not subjective card quality."""
    # Pokemon back has a large yellow logo at top in the upright orientation.
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([13, 90, 95]), np.array([40, 255, 255]))
    h, w = mask.shape
    top = float(np.mean(mask[int(h*.05):int(h*.37), int(w*.08):int(w*.92)] > 0))
    bottom = float(np.mean(mask[int(h*.63):int(h*.95), int(w*.08):int(w*.92)] > 0))
    # Back artwork is sometimes symmetric; use this only as a weak tie breaker.
    return top - bottom


def orient_card(image: np.ndarray, back: bool = False) -> np.ndarray:
    """Choose a portrait/upright orientation after the card rectangle has been extracted."""
    candidates = [image, cv2.rotate(image, cv2.ROTATE_180)]
    # Card extraction returns a 600x840 portrait rectangle. OCR disambiguates 180°.
    ocr_scores = [_ocr_orientation_score(x) for x in candidates]
    if back and abs(ocr_scores[0] - ocr_scores[1]) < 35:
        return max(candidates, key=_back_orientation_score)
    return candidates[int(ocr_scores[1] > ocr_scores[0])]


def _upright_by_ocr(image: np.ndarray) -> np.ndarray:
    rotations = [
        image,
        cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE),
        cv2.rotate(image, cv2.ROTATE_180),
        cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE),
    ]
    return max(rotations, key=_ocr_orientation_score)


def _extract_card(image: np.ndarray, *, back: bool = False, auto_orient: bool = True, boundary=None, original_pixels=False, strict_boundary=False) -> tuple[np.ndarray, bool]:
    height, width = image.shape[:2]
    scale = min(1.0, 1100 / max(height, width))
    work = cv2.resize(image, None, fx=scale, fy=scale) if scale < 1 else image.copy()
    gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY)
    low, high = (17, 55) if strict_boundary else (45, 135)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), low, high)
    distance = cv2.distanceTransform((edges == 0).astype(np.uint8), cv2.DIST_L2, 3) if strict_boundary else None
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8), iterations=2)
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    image_area = work.shape[0] * work.shape[1]
    candidates: list[tuple[float, np.ndarray]] = []
    for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:40]:
        area = cv2.contourArea(contour)
        # Phone photos often show a card occupying only 5-15% of the frame.
        if area < image_area * 0.015 or area > image_area * .92:
            continue
        perimeter = cv2.arcLength(contour, True)
        polygons = [cv2.approxPolyDP(contour, epsilon * perimeter, True) for epsilon in (.018, .025, .035, .05)]
        polygon = next((p for p in polygons if len(p) == 4 and cv2.isContourConvex(p)), None)
        if polygon is None:
            # Rounded card corners sometimes create more than four contour points.
            polygon = cv2.boxPoints(cv2.minAreaRect(contour)).reshape(4, 1, 2)
        source = _order(polygon)
        if strict_boundary:
            h, w = gray.shape
            margin = max(3, round(min(h,w)*.009))
            if ((source < margin).any() or (source >= np.array([w-margin,h-margin])).any()):
                continue
            steps = np.linspace(.12,.88,28)[:,None]
            tolerance = max(3., min(h,w)*.016)
            for a,b in zip(source,np.roll(source,-1,axis=0)):
                xy = np.rint(a+(b-a)*steps).astype(np.int32)
                if np.mean(distance[xy[:,1],xy[:,0]] <= tolerance) < .65:
                    break
            else:
                xy = None
            if xy is not None:
                continue
        side_a = np.linalg.norm(source[1] - source[0])
        side_b = np.linalg.norm(source[2] - source[1])
        short, long = sorted((side_a, side_b))
        if long <= 0:
            continue
        ratio = short / long
        # Standard cards are about 0.714 wide/tall; allow perspective distortion.
        if not .54 <= ratio <= .84:
            continue
        rectangularity = min(1.0, area / max(1.0, side_a * side_b))
        score = area / image_area + rectangularity * .22 - abs(ratio - (600 / 840)) * .35
        candidates.append((score, source))

    if candidates:
        source = max(candidates, key=lambda item: item[0])[1]
        # Rotate landscape point ordering into portrait orientation when necessary.
        if np.linalg.norm(source[1] - source[0]) > np.linalg.norm(source[2] - source[1]):
            source = np.roll(source, -1, axis=0)
        if boundary is not None:
            boundary.extend((float(x)/work.shape[1], float(y)/work.shape[0]) for x,y in source)
        target = np.array([[0, 0], [599, 0], [599, 839], [0, 839]], dtype="float32")
        if original_pixels:
            source = source * np.array([width/work.shape[1], height/work.shape[0]], dtype=np.float32)
        warped = cv2.warpPerspective(image if original_pixels else work, cv2.getPerspectiveTransform(source, target), (600, 840))
        return (orient_card(warped, back=back) if auto_orient else warped), True

    # If edge detection is uncertain, use the same centered 2.5 x 3.5 region
    # displayed by the camera guide. This removes most of the room/person.
    target_ratio = 600 / 840
    guide_height = int(height * .82)
    guide_width = int(guide_height * target_ratio)
    if guide_width > width * .62:
        guide_width = int(width * .52)
        guide_height = int(guide_width / target_ratio)
    left = max(0, (width - guide_width) // 2)
    top = max(0, (height - guide_height) // 2)
    guided = image[top:top + guide_height, left:left + guide_width]
    height, width = guided.shape[:2]
    current_ratio = width / height
    if current_ratio > target_ratio:
        crop_width = int(height * target_ratio)
        left = (width - crop_width) // 2
        crop = guided[:, left:left + crop_width]
    else:
        crop_height = int(width / target_ratio)
        top = (height - crop_height) // 2
        crop = guided[top:top + crop_height, :]
    return cv2.resize(crop, (600, 840)), False


def _centering(card: np.ndarray) -> tuple[float, float, float]:
    gray = cv2.cvtColor(card, cv2.COLOR_BGR2GRAY).astype(np.float32)
    x_energy = np.mean(np.abs(np.diff(gray, axis=1)), axis=0)
    y_energy = np.mean(np.abs(np.diff(gray, axis=0)), axis=1)
    width, height = card.shape[1], card.shape[0]

    left = int(np.argmax(x_energy[int(width * .035):int(width * .20)]) + width * .035)
    right_from_edge = width - int(np.argmax(x_energy[int(width * .80):int(width * .965)]) + width * .80)
    top = int(np.argmax(y_energy[int(height * .025):int(height * .16)]) + height * .025)
    bottom_from_edge = height - int(np.argmax(y_energy[int(height * .84):int(height * .975)]) + height * .84)

    horizontal = 100 * left / max(1, left + right_from_edge)
    vertical = 100 * top / max(1, top + bottom_from_edge)
    deviation = (abs(horizontal - 50) + abs(vertical - 50)) / 2
    return horizontal, vertical, deviation


def _condition(grade: float, photo_quality: int = 100) -> str:
    # DeckFlow descriptive labels, not official grading-company classifications.
    if photo_quality < 30: return "Condition unverified"
    if photo_quality < 50: return "Low confidence — retake recommended"
    if grade >= 10: return "Gem Mint"
    if grade >= 9: return "Mint"
    if grade >= 8: return "Near Mint"
    if grade >= 7: return "Very Good"
    if grade >= 6: return "Good"
    if grade >= 4: return "Moderate Wear"
    if grade >= 2: return "Heavy Wear"
    return "Poor"


# DECKFLOW_CLIP_CONDITION_V1 — pretrained, experimental; NOT PSA grading.
from functools import lru_cache
import os

CONDITION_PROMPTS = (
    "A photo of the back of a pristine Pokemon trading card with sharp corners and no white edge wear.",
    "A photo of the back of a lightly played Pokemon trading card with minor white edge wear.",
    "A photo of the back of a heavily played Pokemon trading card with worn white edges and damaged corners.",
    "A photo of the back of a severely damaged Pokemon trading card with creases, bends and peeling paper.",
)

@lru_cache(maxsize=1)
def _load_clip():
    from transformers import CLIPModel, CLIPProcessor
    model_id = "openai/clip-vit-base-patch32"
    model = CLIPModel.from_pretrained(model_id)
    model.eval()
    return model, CLIPProcessor.from_pretrained(model_id)


def _clip_back_condition(back):
    if os.getenv("DECKFLOW_CLIP_CONDITION_DIAGNOSTIC", "0") != "1":
        return None
    try:
        import torch
        from PIL import Image as PILImage
        model, processor = _load_clip()
        img = PILImage.fromarray(cv2.cvtColor(back, cv2.COLOR_BGR2RGB))
        inputs = processor(text=list(CONDITION_PROMPTS), images=img, return_tensors="pt", padding=True)
        with torch.inference_mode():
            probs = torch.softmax(model(**inputs).logits_per_image[0], dim=-1).tolist()
        labels = ["clean", "light wear", "heavy wear", "severely damaged"]
        idx = max(range(4), key=lambda i: probs[i])
        rough = sum(a*b for a,b in zip(probs, (9.2,7.0,4.0,2.0)))
        return rough, labels[idx], probs[idx]
    except Exception as exc:
        print(f"DeckFlow optional CLIP unavailable: {type(exc).__name__}: {exc}")
        return None


def analyze_card(front_data: bytes, back_data: bytes) -> GradeResult:
    front, front_found = _extract_card(_decode(front_data))
    back, back_found = _extract_card(_decode(back_data), back=True)
    return analyze_crops(front, back, front_found, back_found)


def analyze_crops(front: np.ndarray, back: np.ndarray, front_found: bool, back_found: bool) -> GradeResult:
    hf, vf, df = _centering(front)
    hb, vb, db = _centering(back)

    front_gray = cv2.cvtColor(front, cv2.COLOR_BGR2GRAY)
    back_gray = cv2.cvtColor(back, cv2.COLOR_BGR2GRAY)
    sharpness = min(cv2.Laplacian(front_gray, cv2.CV_64F).var(), cv2.Laplacian(back_gray, cv2.CV_64F).var())
    glare = max(float(np.mean(front_gray > 248)), float(np.mean(back_gray > 248)))
    darkness = max(float(np.mean(front_gray < 18)), float(np.mean(back_gray < 18)))

    front_edge, front_corner = _damage_metrics(front)
    back_edge, back_corner = _damage_metrics(back)
    whitening = max(front_edge, back_edge)
    corner_damage = max(front_corner, back_corner)
    surface_views = (_surface_evidence(front, front_found), _surface_evidence(back, back_found))
    surface_penalty = max((view[0] for view in surface_views if view is not None), default=0.)
    surface_evaluable = all(view is not None for view in surface_views)

    # Front artwork (especially full-art cards) is not a consistent centering border.
    # Back centering is a more stable basis for a conservative provisional score.
    centering_penalty = max(0.0, (db - 4.0) * .08)
    edge_penalty = min(3.0, whitening * 9.0)
    corner_penalty = min(2.0, corner_damage * 3.2)
    # Blur, glare and darkness affect confidence, not the card's condition.
    baseline = max(1.0, min(10.0, 10.0 - centering_penalty - edge_penalty - corner_penalty - surface_penalty))
    clip_signal = _clip_back_condition(back)
    grade = round(max(1.0, min(10.0, baseline)) * 2) / 2

    centering_severity = "none" if (df + db) / 2 < 5 else "low" if (df + db) / 2 < 10 else "medium"
    edge_severity = "none" if whitening < .025 else "low" if whitening < .09 else "medium"
    corner_severity = "none" if corner_damage < .08 else "low" if corner_damage < .25 else "medium" if corner_damage < .5 else "high"
    surface_severity = (
        "high" if surface_penalty >= 2 else "medium" if surface_penalty >= 1
        else "low" if surface_penalty >= .25 or not surface_evaluable else "none"
    )
    surface_summary = []
    for side, view in zip(("Front", "Back"), surface_views):
        if view is None:
            summary = "unassessable — retake with sharp focus and even light"
        elif view[1]:
            summary = f"{view[1]} possible scratch/crease signal(s)"
        else:
            summary = "no strong scratch signal detected"
        surface_summary.append(f"{side}: {summary}")
    surface_summary = "; ".join(surface_summary) + f". Estimated deduction {surface_penalty:.2f}; image signals are not verified damage."
    focus_severity = "none" if sharpness >= 110 else "low" if sharpness >= 55 else "medium"
    defects = [
        {"category": "Centering", "result": f"Front {hf:.0f}/{100-hf:.0f} horizontal; back {hb:.0f}/{100-hb:.0f}", "severity": centering_severity},
        {"category": "Corners", "result": f"Possible corner damage score: {corner_damage * 100:.0f}%", "severity": corner_severity},
        {"category": "Edges", "result": f"Possible whitening score: {whitening * 100:.1f}%", "severity": edge_severity},
        {"category": "Surface", "result": surface_summary, "severity": surface_severity},
        {"category": "Photo quality", "result": f"Focus score {sharpness:.0f}", "severity": focus_severity},
    ]
    # Look for dark background connected to an edge and extending into the
    # rectified card. This is a retake cue, never a tear diagnosis or deduction.
    for side, gray in (("Front", front_gray), ("Back", back_gray)):
        inset = np.zeros_like(gray)
        h, w = gray.shape
        dark = (gray < 28).astype(np.uint8)
        _, labels, stats, _ = cv2.connectedComponentsWithStats(dark)
        border = np.unique(np.concatenate((labels[0, w//8:-w//8], labels[-1, w//8:-w//8],
                                           labels[h//8:-h//8, 0], labels[h//8:-h//8, -1])))
        inset[h//30:-h//30, w//30:-w//30] = 1
        if any(25 <= stats[i, cv2.CC_STAT_AREA] <= w*h*.035 and
               np.count_nonzero(inset & (labels == i)) >= 35 for i in border if i):
            defects.append({"category":"Possible edge break", "severity":"medium",
                            "result":f"{side}: possible tear, missing edge, or shadow. Keep the card flat and upload an angled video; don't bend a damaged card."})
    if clip_signal:
        _, ai_label, ai_similarity = clip_signal
        defects[4]["result"] += f" | Experimental CLIP: {ai_label} (relative text match {ai_similarity:.0%}, not grading confidence)"
    quality = min(1.0, sharpness / 180.0) * (1 - min(.6, glare + darkness))
    # Confidence is only acquisition quality, not probability of PSA agreement.
    confidence = max(.25, min(.72, .30 + quality * .25 + .08 * int(front_found) + .08 * int(back_found)))
    note = "Card boundaries detected on both images." if front_found and back_found else "One or both card boundaries used a centered fallback crop; retake against a plain dark background for better accuracy."
    scores = {
        "Photo quality": round(quality * 100),
        "Centering": round(max(0, 100 - db * 2)),
        "Corners": round(100 * (1 - min(1, corner_damage))),
        "Edges": round(100 * (1 - min(1, whitening))),
    }
    measurements = {"focus_variance": round(float(sharpness), 1), "highlight_pixels_pct": round(glare*100, 1),
                    "edge_whitening_signal_pct": round(whitening*100, 1), "corner_wear_signal_pct": round(corner_damage*100, 1),
                    "surface_scratch_penalty": round(surface_penalty, 3), "surface_evaluable": float(surface_evaluable)}
    return GradeResult(grade, round(confidence, 2), f"{hf:.0f}/{100-hf:.0f} front, {hb:.0f}/{100-hb:.0f} back", defects, _condition(grade, scores["Photo quality"]), note, scores, {"front_lr": hf, "front_tb": vf, "back_lr": hb, "back_tb": vb}, measurements)
