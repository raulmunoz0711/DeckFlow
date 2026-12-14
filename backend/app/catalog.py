"""Strict TCGdex SQLite matching. Never confuse 018/159 with 018/160."""
from __future__ import annotations
import os,re,sqlite3
from pathlib import Path
from difflib import SequenceMatcher
DB=Path(os.getenv('DECKFLOW_CATALOG_DB','/app/data/pokemon_cards.sqlite3'))
def connect():
 DB.parent.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(DB,timeout=15)
 db.execute('''CREATE TABLE IF NOT EXISTS cards (id TEXT PRIMARY KEY,language TEXT NOT NULL,name TEXT NOT NULL,local_id TEXT NOT NULL,card_number TEXT NOT NULL,set_id TEXT,set_name TEXT,image_url TEXT)''')
 db.execute('CREATE INDEX IF NOT EXISTS cards_local ON cards(local_id)')
 db.execute('CREATE INDEX IF NOT EXISTS cards_name ON cards(name COLLATE NOCASE)')
 return db
def count():
 with connect() as db:return db.execute('SELECT COUNT(*) FROM cards').fetchone()[0]
def norm_number(s):
 m=re.fullmatch(r'\s*0*(\d+)\s*/\s*0*(\d+)\s*',str(s))
 return (int(m[1]),int(m[2])) if m else None
# DECKFLOW_NUMBER_FIX_V1: tolerate catalog set-total differences; confirm ambiguous printings.
def candidates(query: str, limit=6):
    query = query.strip()
    number_match = re.search(r'(?<!\d)(\d{1,4})\s*/\s*(\d{1,4})(?!\d)', query)
    wanted = norm_number(number_match.group(0)) if number_match else None
    # Remove the number from OCR/hint; avoid matching V with VSTAR.
    name = re.sub(r'\d{1,4}\s*/\s*\d{1,4}', ' ', query).strip().lower()
    name = re.sub(r'[^a-z0-9 ]', ' ', name)
    name = ' '.join(name.split())
    if not name or len(name) < 3:
        return []
    with connect() as db:
        db.row_factory = sqlite3.Row
        # The name filter prevents a huge number-only match across different sets.
        rows = db.execute(
            'SELECT * FROM cards WHERE name LIKE ? COLLATE NOCASE LIMIT 3000',
            ('%' + name + '%',),
        ).fetchall()
    ranked = []
    for row in rows:
        card_name = ' '.join(re.sub(r'[^a-z0-9 ]', ' ', row['name'].lower()).split())
        # Exact name, or close OCR spelling. Do not accept Charizard VSTAR for Charizard V.
        if card_name != name and SequenceMatcher(None, name, card_name).ratio() < .92:
            continue
        stored_number = norm_number(row['card_number'])
        if wanted:
            if stored_number is None or stored_number[0] != wanted[0]:
                continue
            # Full match ranks first. Same numerator with different denominator
            # remains a candidate requiring employee confirmation.
            number_score = 100 if stored_number == wanted else 35
        else:
            number_score = 0
        score = number_score + (40 if card_name == name else 0)
        ranked.append((score, dict(row)))
    ranked.sort(key=lambda item: (-item[0], item[1]['set_name'] or '', item[1]['id']))
    return [
        {
            'card_name': row['name'],
            'set_name': row['set_name'] or 'Unknown set',
            'card_number': row['card_number'],
            'variant': 'TCGdex catalog candidate — confirm printing',
            'tcgdex_id': row['id'],
            'justtcg_id': None,
            'image_url': row['image_url'],
            'match_basis': 'exact_number' if wanted and norm_number(row['card_number']) == wanted else 'name_and_collector_prefix' if wanted else 'name',
        }
        for _, row in ranked[:limit]
    ]



# DECKFLOW_LIVE_CATALOG_V1
async def live_candidates(query: str, set_hint: str = "") -> list[dict]:
    """Resolve explicit English name/number hints against TCGdex, not demo IDs."""
    import httpx
    match = re.search(r"(?<!\d)(\d{1,4})\s*/\s*(\d{1,4})(?!\d)", query)
    wanted = (int(match[1]), int(match[2])) if match else None
    def norm(value):
        return " ".join(re.sub(r"[^a-z0-9 ]", " ", str(value or "").casefold()).split())
    name = norm(query[:match.start()] + " " + query[match.end():]) if match else norm(query)
    if len(name) < 3:
        return []
    base = "https://api.tcgdex.net/v2/en"
    import asyncio
    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=True) as client:
            res = await client.get(base + "/cards", params={"name": "like:" + name, "pagination:itemsPerPage": 100})
            res.raise_for_status()
            rows = res.json()
            if not isinstance(rows, list):
                return []
            ids = [r["id"] for r in rows if isinstance(r, dict) and (norm(r.get("name")) == name or (not wanted and name in norm(r.get("name")))) and (not wanted or (str(r.get("localId", "")).isdigit() and int(r["localId"]) == wanted[0])) and re.fullmatch(r"[A-Za-z0-9_.+-]+", str(r.get("id", "")))]
            ids = sorted(ids, key=lambda cid: next((norm(r.get("name")) != name for r in rows if isinstance(r,dict) and r.get("id")==cid), True))[:20]
            async def detail(cid):
                from urllib.parse import quote
                try:
                    r = await client.get(base + "/cards/" + quote(cid, safe=""))
                    r.raise_for_status()
                    c = r.json()
                    st = c.get("set") or {}
                    counts = st.get("cardCount") or {}
                    if c.get("id") != cid or (norm(c.get("name")) != name and (wanted or name not in norm(c.get("name")))) or (wanted and int(c.get("localId")) != wanted[0]):
                        return None
                    if set_hint and norm(st.get("name")) != norm(set_hint):
                        return None
                    if wanted and wanted[1] not in (counts.get("official"), counts.get("total")):
                        return None
                    return {"card_name": c["name"], "set_name": st.get("name", "Unknown set"), "card_number": f"{c['localId']}/{wanted[1] if wanted else (counts.get('official') or counts.get('total') or '?')}", "variant": "TCGdex live catalog candidate — confirm printing", "tcgdex_id": "en:" + cid, "justtcg_id": None, "image_url": c.get("image"), "match_basis": "exact_number" if wanted and len(rows)<100 else "name"}
                except (httpx.HTTPError, ValueError, TypeError, AttributeError, KeyError):
                    return None
            return [r for r in await asyncio.gather(*(detail(cid) for cid in ids)) if r is not None]
    except (httpx.HTTPError, ImportError, OSError, ValueError, TypeError):
        return []
