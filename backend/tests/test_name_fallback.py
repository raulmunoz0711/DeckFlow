import asyncio
import httpx
from fastapi.testclient import TestClient
from app import catalog, identification, main

def test_live_pineco_name_without_number(monkeypatch):
    real = httpx.AsyncClient
    def serve(req):
        if req.url.path.endswith('/cards'):
            assert req.url.params['name'] == 'like:pineco'
            return httpx.Response(200,json=[{'id':'test-1','name':'Pineco','localId':'001'}])
        return httpx.Response(200,json={'id':'test-1','name':'Pineco','localId':'001','set':{'name':'Test','cardCount':{'official':100}}})
    monkeypatch.setattr(httpx,'AsyncClient',lambda **kw: real(transport=httpx.MockTransport(serve),**kw))
    rows=asyncio.run(catalog.live_candidates('Pineco'))
    assert rows[0]['card_name']=='Pineco' and rows[0]['match_basis']=='name'

def test_lookup_empty_local_catalog(monkeypatch,tmp_path):
    monkeypatch.setattr(catalog,'DB',tmp_path/'empty.sqlite')
    async def live(q,set_name=''):
        assert q=='Pineco'
        return [{'card_name':'Pineco','match_basis':'name'}]
    monkeypatch.setattr(catalog,'live_candidates',live)
    assert TestClient(main.app).get('/api/card-lookup',params={'q':'Pineco'}).json()['matches'][0]['card_name']=='Pineco'

def test_selected_name_only(monkeypatch):
    monkeypatch.setattr(identification,'_ocr_candidates',lambda *_: [])
    monkeypatch.setattr(identification,'_read_selected_name',lambda *_: ['Pineco'])
    monkeypatch.setattr(identification,'catalog_candidates',lambda *_: [])
    async def live(q):
        assert q=='Pineco'
        return [{'card_name':'Pineco','match_basis':'name'}]
    monkeypatch.setattr(identification,'live_candidates',live)
    rows,_=asyncio.run(identification.identify_card_candidates(b'x',name_region=object()))
    assert rows[0]['card_name']=='Pineco'
