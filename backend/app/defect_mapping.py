# NEW: Video and 3D grading — candidate back-border whitening regions.
import cv2
import numpy as np


def map_defects(back_frames):
    masks = []
    for card in back_frames:
        hsv = cv2.cvtColor(card, cv2.COLOR_BGR2HSV)
        h, w = hsv.shape[:2]
        border = np.zeros((h, w), dtype=bool)
        n = 12
        border[:n, :] = border[-n:, :] = True
        border[:, :n] = border[:, -n:] = True
        masks.append(border & (hsv[:, :, 1] < 75) & (hsv[:, :, 2] > 155))
    if not masks:
        return []
    # Require repeat observations; these are not confirmed defects.
    votes = np.sum(masks, axis=0)
    if len(masks) < 2:
        return []
    mask = (votes >= max(2, (len(masks) + 1) // 2)).astype(np.uint8)
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    h, w = mask.shape
    regions = []
    for x, y, rw, rh, area in stats[1:]:
        if area >= 12:
            regions.append({"side": "back", "x": float(x / w), "y": float(y / h),
                            "width": float(rw / w), "height": float(rh / h),
                            "label": "Possible edge whitening (unverified)", "area": int(area)})
    return sorted(regions, key=lambda r: r["area"], reverse=True)[:20]
