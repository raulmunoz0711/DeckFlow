"""Conservative measurements from a card rim photographed on matte black."""
import cv2
import numpy as np


EDGE_NAMES = ("left", "right", "top", "bottom")


def holds_full_face(image, corners):
    """Require visible, dark matte background beyond all four sides of the guide."""
    points = np.asarray(corners, dtype=np.float32)
    if points.shape != (4,2) or cv2.contourArea(points) < .15:
        return False
    height,width = image.shape[:2]
    points = points * np.array([width,height],dtype=np.float32)
    center = points.mean(axis=0)
    if not (.35*width <= center[0] <= .65*width and .35*height <= center[1] <= .65*height):
        return False
    for a,b in zip(points,np.roll(points,-1,axis=0)):
        edge = a + np.linspace(.20,.80,21)[:,None]*(b-a)
        out = edge + .09*(edge-center)
        xy = np.rint(out).astype(int)
        if np.any(xy<0) or np.any(xy >= (width,height)):
            return False
        values = image[xy[:,1],xy[:,0]].mean(axis=1)
        if np.percentile(values,80) > 94 or np.percentile(values,85)-np.percentile(values,15) > 38:
            return False
    return True


def inspect_edge(image):
    """Return local whitening fraction and curvature, or None if not readable.

    The perspective/holder is unknown, so curvature is a retake cue only.
    Uniformly light exposed paper is normal and is not counted as whitening.
    """
    h, w = image.shape[:2]
    scale = min(1., 1100 / max(h, w))
    if scale < 1:
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    border = np.concatenate((gray[:h//8].ravel(), gray[-h//8:].ravel()))
    background = float(np.median(border))
    if background > 92 or np.percentile(border, 80) - np.percentile(border, 20) > 38:
        return None
    mask = (gray > max(45, background + 28)).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, min(19,max(5,w//55))), np.uint8))
    _, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    possible = []
    for i, (x,y,ww,hh,area) in enumerate(stats[1:], 1):
        if (.42*w <= ww <= .96*w and 3 <= hh <= .18*h and ww >= 5*hh
                and x > 1 and x+ww < w-1 and abs(y+hh/2-h/2) < .26*h and area > ww):
            possible.append((ww, i, x))
    if not possible:
        return None
    width, label, x = max(possible)
    columns, centers, brightness, chroma, widths = [], [], [], [], []
    for col in range(x+round(.10*width), x+round(.90*width)):
        ys = np.flatnonzero(labels[:,col] == label)
        if len(ys) < 2:
            continue
        pixels = image[ys,col].astype(np.float32)
        columns.append(col)
        centers.append(float(np.median(ys)))
        brightness.append(float(np.mean(gray[ys,col])))
        chroma.append(float(np.median(np.ptp(pixels,axis=1))))
        widths.append(len(ys))
    if len(columns) < .68*width or np.median(widths) < 3 or np.median(widths) > .06*h:
        return None
    if np.percentile(widths,90) > max(3., 2.8*np.median(widths)):
        return None
    xx = np.linspace(-1.,1.,len(columns))
    line = np.polyfit(xx,centers,1)
    trend = np.polyval(np.polyfit(xx,centers,2),xx)
    if abs(line[0])*2 > .13*width or np.percentile(np.abs(np.asarray(centers)-trend),90) > max(2., .004*width):
        return None
    bow = float(np.max(np.abs(trend-np.polyval(line,xx))))/width
    brightness = np.asarray(brightness, dtype=np.float32)
    window = max(21, round(width*.16)) | 1
    base = cv2.blur(brightness.reshape(1,-1), (window,1)).ravel()
    bright = (brightness >= 165) & (brightness-base >= 32) & (np.asarray(chroma)<=44)
    # Isolated highlights are not adequate evidence. Require multiple
    # neighboring columns and ignore broad glare rather than guessing.
    bright = cv2.morphologyEx(bright.astype(np.uint8).reshape(1,-1), cv2.MORPH_OPEN,
                              np.ones((1,max(4,round(width*.012))),np.uint8)).ravel()
    white_fraction = float(np.mean(bright))
    if np.mean(brightness>=247) > .20 or white_fraction > .22:
        return None
    return white_fraction, bow


def inspect_all(images):
    views = {side:inspect_edge(images[side]) for side in EDGE_NAMES if side in images}
    measured = [result[0] for result in views.values() if result is not None]
    # Max across views, not a sum: the same defect may appear in both face
    # and rim images. This is a bounded, uncalibrated grading signal.
    penalty = min(.75, max(measured,default=0.)*8)
    return views, penalty
