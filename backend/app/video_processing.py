import cv2
import numpy as np

from app.grading import _extract_card


def extract_frames(video_path, sample_fps=3):
    video = cv2.VideoCapture(str(video_path))

    if not video.isOpened():
        video.release()
        raise ValueError("Could not open video")

    fps = video.get(cv2.CAP_PROP_FPS)

    if not np.isfinite(fps) or fps <= 0:
        video.release()
        raise ValueError("Invalid video FPS")

    interval = max(1, round(fps / sample_fps))

    frames = []
    frame_number = 0

    try:
        while True:
            success, frame = video.read()

            if not success:
                break

            if frame_number % interval == 0:
                frames.append(frame)

            frame_number += 1

    finally:
        video.release()

    if not frames:
        raise ValueError("No frames extracted")

    return frames


def calculate_sharpness(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    return cv2.Laplacian(gray, cv2.CV_64F).var()


def select_best_frames(frames, limit=10):
    ranked_frames = sorted(
        frames,
        key=calculate_sharpness,
        reverse=True
    )

    return ranked_frames[:limit]


def process_video(video_path, back=False):
    frames = extract_frames(video_path)
    best_frames = select_best_frames(frames)

    card_frames = []

    for frame in best_frames:
        card, found = _extract_card(
            frame,
            back=back,
            auto_orient=True
        )

        if found:
            card_frames.append(card)

    if not card_frames:
        raise ValueError("No card detected in video")

    return card_frames