import json
from unittest.mock import AsyncMock
import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from app.manual_alignment import rectify
from app import main

CORNERS = [[.1,.1],[.9,.12],[.85,.9],[.12,.88]]

def test_rectify_and_name():
    img = np.full((480,640,3),120,np.uint8)
    crop,name = rectify(img,json.dumps({'corners':CORNERS,'name':[.2,.2,.7,.3]}))
    assert crop.shape == (840,600,3)
    assert name.shape == (48,320,3)
    assert crop.mean() == 120

@pytest.mark.parametrize('corners',[[[0,0],[1,1],[1,0],[0,1]],[[.1,.1]]*4,[[-1,0],[1,0],[1,1],[0,1]]])
def test_bad_quad(corners):
    with pytest.raises(ValueError,match='Invalid manual alignment'):
        rectify(np.zeros((480,640,3),np.uint8),json.dumps({'corners':corners}))

def test_guided_manual_both_faces_and_phone(monkeypatch):
    monkeypatch.setenv('DECKFLOW_AI_ENABLED','0')
    monkeypatch.setattr(main,'REPEAT_REPORTS',{})
    ocr = AsyncMock(return_value=([], 'offline'))
    monkeypatch.setattr(main,'identify_card_candidates',ocr)
    files={side:(side+'.png',cv2.imencode('.png',np.full((480,640,3),color,np.uint8))[1].tobytes(),'image/png') for side,color in [('front',110),('back',140)]}
    data={'two_view':'true','front_alignment':json.dumps({'corners':CORNERS,'name':[.2,.2,.7,.3]}),'back_alignment':json.dumps({'corners':CORNERS})}
    with TestClient(main.app) as client:
        result=client.post('/api/assessments',files=files,data=data)
        assert result.status_code==200,result.text
        assert result.json()['crop_status']=='Manual card alignment used'
        assert ocr.call_args.kwargs['name_region'].size>0
        sid=client.post('/api/mobile-sessions',data={'public_base_url':'https://example.test'}).json()['session_id']
        result=client.post(f'/api/mobile-sessions/{sid}/guided-photos',files=files,data=data)
        assert result.status_code==200,result.text
        assert client.get(f'/api/mobile-sessions/{sid}/video-report').json()['crop_status']=='Manual card alignment used'
