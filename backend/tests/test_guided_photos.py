from unittest.mock import AsyncMock

import cv2
import numpy as np
from fastapi.testclient import TestClient

from app import main
from app.edge_capture import EDGE_NAMES, holds_full_face, inspect_edge
from app.grading import crop_preview, _decode
from test_auto_scan import placed_card
from test_shipped_samples import sample_folder  # noqa: F401


def rim(mark=False, bow=False, shade=120):
    image = np.full((480,640,3),17,np.uint8)
    for x in range(70,570):
        y=240 + (round(19*((x-320)/250)**2) if bow else 0)
        image[y-4:y+5,x] = 230 if mark and 265<=x<295 else shade
    return image


def encoded(image):
    return cv2.imencode(".png",image)[1].tobytes()


def test_rim_rejects_no_edge_and_distinguishes_white_patch_and_bow():
    assert inspect_edge(np.full((480,640,3),25,np.uint8)) is None
    white,bow = inspect_edge(rim(shade=175))
    assert white == 0 and bow < .001
    assert inspect_edge(rim(mark=True))[0] >= .04
    assert inspect_edge(rim(bow=True))[1] > .006


def test_dark_margin_rejects_interior_art_rectangle():
    gray = np.full((480,640,3),130,np.uint8)
    quad = [(0.3,0.2),(0.7,0.2),(0.7,0.8),(0.3,0.8)]
    assert not holds_full_face(gray,quad)
    assert holds_full_face(np.full_like(gray,22),quad)


def test_no_fallback_magnification_on_uncertain_crop():
    from base64 import b64decode
    original=np.zeros((400,600,3),np.uint8)
    preview,found=crop_preview(encoded(original))
    assert not found
    assert _decode(b64decode(preview.split(',',1)[1])).shape == original.shape


def test_guided_upload_changes_grade_and_requires_all_views(sample_folder,monkeypatch):
    monkeypatch.setattr(main,"REPEAT_REPORTS",{})
    monkeypatch.setattr(main,"identify_card_candidates",AsyncMock(return_value=([],"offline")))
    faces = {side:(side+".png",encoded(placed_card(sample_folder/name)),"image/png") for side,name in
             (("front","charizard_front.jpg"),("back","card-back.png"))}
    edges = {"edge_"+side:(side+".png",encoded(rim(shade=120+i)),"image/png") for i,side in enumerate(EDGE_NAMES)}
    with TestClient(main.app) as client:
        assert client.post("/api/assessments",files={**faces,"edge_left":edges["edge_left"]}).status_code == 422
        baseline=client.post("/api/assessments",files={**faces,**edges})
        assert baseline.status_code == 200, baseline.text
        session=client.post("/api/mobile-sessions",data={"public_base_url":"https://example.test"}).json()["session_id"]
        edges["edge_left"]=("left.png",encoded(rim(mark=True)),"image/png")
        upload=client.post(f"/api/mobile-sessions/{session}/guided-photos",files={**faces,**edges})
        assert upload.status_code == 200, upload.text
        marked=client.get(f"/api/mobile-sessions/{session}/video-report").json()
    assert marked["estimated_grade"] < baseline.json()["estimated_grade"]
    assert marked["edge_review"]["left"]["whitening_pct"] > 0


def test_two_view_phone_scan_with_no_edges_or_one_edge(sample_folder, monkeypatch):
    monkeypatch.setattr(main,"REPEAT_REPORTS",{})
    monkeypatch.setattr(main,"identify_card_candidates",AsyncMock(return_value=([],"offline")))
    faces = {side:(side+".png",encoded(placed_card(sample_folder/name)),"image/png") for side,name in
             (("front","charizard_front.jpg"),("back","card-back.png"))}
    with TestClient(main.app) as client:
        for side, file in faces.items():
            check=client.post("/api/scan-outline",files={"frame":file},data={"photo_side":side})
            assert check.status_code == 200 and check.json()["ready"] is True
            opposite="front" if side=="back" else "back"
            assert client.post("/api/scan-outline",files={"frame":file},data={"photo_side":opposite}).json()["ready"] is False
        sid=client.post("/api/mobile-sessions",data={"public_base_url":"https://example.test"}).json()["session_id"]
        url=f"/api/mobile-sessions/{sid}"
        bare=client.post(f"{url}/guided-photos",files=faces,data={"two_view":"true"})
        assert bare.status_code == 200, bare.text
        assert client.get(f"{url}/video-report").json()["edge_review"] is None
        add_edge=client.post(f"{url}/guided-photos",files={**faces,"edge_left":("rim.png",encoded(rim()),"image/png")},data={"two_view":"true"})
        assert add_edge.status_code == 200, add_edge.text
        assert set(client.get(f"{url}/video-report").json()["edge_review"]) == {"left"}
