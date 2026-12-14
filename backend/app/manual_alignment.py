"""Validate user-selected normalized coordinates and rectify the original photo."""
import json
import cv2
import numpy as np


def rectify(image, alignment):
    try:
        data = json.loads(alignment)
        pts = np.asarray(data['corners'], dtype=np.float32)
        if pts.shape != (4, 2) or not np.isfinite(pts).all() or np.any(pts < 0) or np.any(pts > 1):
            raise ValueError()
        h, w = image.shape[:2]
        pts = pts * np.array([w-1, h-1], dtype=np.float32)
        if not cv2.isContourConvex(pts) or cv2.contourArea(pts, oriented=True) < w*h*.025:
            raise ValueError()
        target = np.array([[0,0],[599,0],[599,839],[0,839]], dtype=np.float32)
        matrix = cv2.getPerspectiveTransform(pts,target)
        crop = cv2.warpPerspective(image,matrix,(600,840))
        name = None
        if data.get('name') is not None:
            box = np.asarray(data['name'],dtype=float)
            if box.shape != (4,) or not np.isfinite(box).all() or np.any(box<0) or np.any(box>1) or box[2]-box[0]<.01 or box[3]-box[1]<.01:
                raise ValueError()
            x0,y0,x1,y1 = (box*np.array([w,h,w,h])).astype(int)
            name = image[y0:y1,x0:x1]
            if name.size == 0: raise ValueError()
        return crop,name
    except (ValueError,TypeError,KeyError,cv2.error,AttributeError) as exc:
        raise ValueError('Invalid manual alignment. Set the four corners clockwise from top left and keep the name box inside the photo.') from exc
