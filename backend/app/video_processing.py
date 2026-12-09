# NEW: Video and 3D grading — bounded video decoding and card selection.

import cv2
import numpy as np
from app.grading import _extract_card, orient_card

MAX_SECONDS = 30
MAX_PIXELS = 3840 * 2160
MAX_DECODED = 1800


def extract_frames(video_path, sample_fps=3):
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
                scale = min(1, 1100 / max(frame.shape[:2]))

                if scale < 1:
                    frame = cv2.resize(
                        frame, None, fx=scale, fy=scale
                    )

                frames.append(frame)

        if not frames:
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


def process_video(video_path, back=False):

    # Detect the card before evaluating image quality.
    frames = extract_frames(video_path)
    candidates = []

    for index, frame in enumerate(frames):
        card, found = _extract_card(
            frame,
            back=back,
            auto_orient=False
        )

        if found:
            candidates.append((quality(card), index, card))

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

    for _, index, card in candidates:

        if any(abs(index - earlier) < 2 for earlier in used):
            continue

        selected.append(orient_card(card, back=back))
        used.append(index)

        if len(selected) >= 5:
            break

    return selected