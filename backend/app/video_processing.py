# NEW: Video and 3D grading — bounded video decoding and card selection.

import cv2
import numpy as np
from functools import lru_cache
from pathlib import Path
from app.grading import _extract_card, orient_card

MAX_SECONDS = 30
MAX_PIXELS = 3840 * 2160
MAX_DECODED = 1800
MIN_USABLE_FRAMES = 3


def extract_frames(video_path, sample_fps=3, *, visitor=None):
    if not 0 < sample_fps <= 3:
        raise ValueError("Invalid sampling rate")

    video = cv2.VideoCapture(str(video_path))

    try:
        fps = video.get(cv2.CAP_PROP_FPS)
        count = video.get(cv2.CAP_PROP_FRAME_COUNT)
        width = video.get(cv2.CAP_PROP_FRAME_WIDTH)
        height = video.get(cv2.CAP_PROP_FRAME_HEIGHT)

        if not video.isOpened() or not np.isfinite(fps) or not 0 < fps <= 60:
            raise ValueError("Unsupported video or frame rate")

        if width * height > MAX_PIXELS or count > fps * MAX_SECONDS:
            raise ValueError("Record at most 30 seconds at 4K or lower")

        interval = max(1, round(fps / sample_fps))
        frames = []

        for i in range(min(MAX_DECODED, int(fps * MAX_SECONDS)) + 1):
            ok, frame = video.read()

            if not ok:
                break

            if i >= min(MAX_DECODED, int(fps * MAX_SECONDS)):
                raise ValueError("Video exceeds processing limit")

            if frame.shape[0] * frame.shape[1] > MAX_PIXELS:
                raise ValueError("Video resolution exceeds limit")

            if i % interval == 0:
                if visitor is not None:
                    visitor(i / fps, frame)
                    continue
                scale = min(1, 1100 / max(frame.shape[:2]))

                if scale < 1:
                    frame = cv2.resize(
                        frame, None, fx=scale, fy=scale
                    )

                frames.append(frame)

        if not frames and visitor is None:
            raise ValueError("No video frames extracted")

        return frames

    finally:
        video.release()


def calculate_sharpness(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def quality(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    glare = float(np.mean(gray > 248))
    dark = float(np.mean(gray < 18))

    return calculate_sharpness(frame) / (1 + 5 * glare + 3 * dark)


def select_best_frames(frames, limit=10):
    return sorted(
        frames,
        key=quality,
        reverse=True
    )[:limit]


def process_video(video_path, back=False, evidence=None):

    # Detect the card before evaluating image quality.
    frames = extract_frames(video_path)
    candidates = []

    for index, frame in enumerate(frames):
        boundary = []
        card, found = _extract_card(
            frame,
            back=back,
            auto_orient=False,
            boundary=boundary
        )

        if found:
            candidates.append((quality(card), index, card, frame, boundary))

    if not candidates:
        raise ValueError(
            "No full card detected. Use a dark background "
            "and keep all corners visible."
        )

    # Select frames from different moments in the recording.
    candidates.sort(
        reverse=True,
        key=lambda item: item[0]
    )

    selected = []
    used = []

    for _, index, card, frame, boundary in candidates:

        if any(abs(index - earlier) < 2 for earlier in used):
            continue

        selected.append(orient_card(card, back=back))
        if evidence is not None and len(evidence) < 3:
            from app.grading import encode_preview
            h, w = frame.shape[:2]
            overlay = frame.copy()
            points = np.array([(round(x*w), round(y*h)) for x,y in boundary], dtype=np.int32)
            cv2.polylines(overlay, [points], True, (0, 224, 255), max(3, w//180), cv2.LINE_AA)
            scale = min(1.0, 520 / max(h, w))
            if scale < 1:
                overlay = cv2.resize(overlay, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            evidence.append({"frame":index, "preview":encode_preview(overlay)})
        used.append(index)

        if len(selected) >= 5:
            break

    if len(selected) < MIN_USABLE_FRAMES:
        side = "back" if back else "front"
        raise ValueError(
            f"Not enough clear {side} video frames. Record a few seconds "
            "with the full card visible and move the camera slowly."
        )
    return selected


def _back_features(img):
    gray = cv2.cvtColor(cv2.resize(img, (40,56), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    return gray[4:-4,4:-4].astype(np.float32)


@lru_cache(maxsize=1)
def _back_reference():
    return _back_features(cv2.imread(str(Path(__file__).with_name("pokemon_back_reference.png"))))


def scan_observation(frame, original_pixels=False, *, outline_only_ok=False):
    boundary = []
    card, found = _extract_card(frame, auto_orient=False, boundary=boundary, original_pixels=original_pixels, strict_boundary=True)
    if not found:
        return None
    quad = np.asarray(boundary, dtype=np.float32)
    area = cv2.contourArea(quad)
    h,w = frame.shape[:2]
    pixels = quad * np.array([w,h])
    if not .11 <= area <= .78 or min(np.linalg.norm(pixels-np.roll(pixels,1,axis=0),axis=1)) < min(h,w)*.30:
        return None
    sharpness = calculate_sharpness(card)
    if sharpness < 38:
        # Draw the detected boundary during motion, but don't count the view
        # toward capture coverage or admit it into grading.
        return (card, boundary, "unknown", area, sharpness, 0.) if outline_only_ok else None
    feature = _back_features(card)
    ref = _back_reference()
    score = max(float(cv2.matchTemplate(f, ref, cv2.TM_CCOEFF_NORMED)[0,0])
                for f in (feature, np.ascontiguousarray(feature[::-1,::-1])))
    side = "back" if score >= .56 else "front" if score < .33 else "unknown"
    return card, boundary, side, area, sharpness, score


def process_single_video(video_path, flip_seconds=None):
    """Find the two faces from image evidence; legacy flip markers are ignored."""
    best = {"front": [], "back": []}
    counts = {"front": 0, "back": 0}

    def observe(seconds, frame):
        observation = scan_observation(frame, original_pixels=True)
        if observation is None:
            return
        card, boundary, side, area, _, match = observation
        if side == "unknown":
            return
        counts[side] += 1
        score = np.log1p(quality(card)) + 5*area + (match if side == "back" else 0)
        bucket = best[side]
        if len(bucket) == 8 and score <= bucket[-1][0]:
            return
        h, w = frame.shape[:2]
        scale = min(1., 520/max(h,w))
        preview = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        ph, pw = preview.shape[:2]
        points = np.array([(round(x*pw), round(y*ph)) for x,y in boundary], dtype=np.int32)
        cv2.polylines(preview, [points], True, (0, 224, 255), 2, cv2.LINE_AA)
        bucket.append((score, seconds, card, preview, area))
        bucket.sort(key=lambda row: row[0], reverse=True)
        del bucket[8:]

    extract_frames(video_path, visitor=observe)
    if min(counts.values()) < MIN_USABLE_FRAMES:
        missing = "front" if counts["front"] < MIN_USABLE_FRAMES else "back"
        raise ValueError(f"Couldn't verify the full {missing} face. Use a plain background and hold each face steady for three seconds. The prototype expects the standard blue Pokémon back.")
    best["front"] = [row for row in best["front"] if row[4] >= .65*best["back"][0][4]]
    if len(best["front"]) < MIN_USABLE_FRAMES:
        raise ValueError("The front looks cropped or too small compared with the back. Keep the same distance when turning the card.")
    from app.grading import encode_preview
    cards = [orient_card(best[side][0][2], back=side == "back") for side in ("front","back")]
    def same_view(a, b):
        def small(img):
            return cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (48, 64)).astype(np.float32)
        base = small(a)
        return any(float(np.mean(np.abs(base - small(other)))) < 13.
                   for other in (b, cv2.rotate(b, cv2.ROTATE_180)))
    if same_view(*cards):
        raise ValueError("The two sides look the same. Show the front and the blue Pokémon back.")
    evidence = {side:[{"frame":i, "seconds":round(seconds, 2), "preview":encode_preview(preview), "face_crop":encode_preview(orient_card(card,back=side=="back"))}
                      for i, (_,seconds,card,preview,_) in enumerate(sorted(bucket[:3],key=lambda row:row[1]))]
                for side,bucket in best.items()}
    return cards, evidence
