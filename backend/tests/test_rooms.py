"""One room, several photos (group_rooms.py). Needs the live data with rooms.json applied."""
from collections import Counter

import psycopg
from conftest import client
from pipeline.search import by_text, similar_to
from pipeline.store import DSN


def _rooms(ids):
    with psycopg.connect(DSN) as c:
        return dict(c.execute("SELECT id, phong FROM space WHERE id = ANY(%s)", (list(ids),)).fetchall())


def test_visitors_see_one_photo_per_room_preferring_the_cover():
    rows = client.get("/spaces", params={"limit": 200, "theo_phong": 1}).json()
    rooms = _rooms(r["id"] for r in rows)
    assert max(Counter(p for p in rooms.values() if p).values()) == 1
    with psycopg.connect(DSN) as c:  # a room with a published cover shows that cover
        covers = {i for (i,) in c.execute("SELECT id FROM space WHERE dai_dien AND review_status = 'published'")}
    assert covers and covers <= set(rooms)


def test_saved_ids_come_back_even_when_not_the_cover():
    with psycopg.connect(DSN) as c:
        ids = [i for (i,) in c.execute("SELECT id FROM space WHERE phong IS NOT NULL AND NOT dai_dien "
                                       "AND review_status = 'published' LIMIT 3")]
    assert ids and {r["id"] for r in client.get("/spaces", params={"ids": ",".join(map(str, ids))}).json()} == set(ids)


def test_similar_and_search_never_repeat_a_room():
    with psycopg.connect(DSN) as c:
        sid, path, room = c.execute("SELECT id, relative_path, phong FROM space WHERE phong IS NOT NULL "
                                    "AND review_status = 'published' ORDER BY id LIMIT 1").fetchone()
    sim = _rooms(r[4] for r in similar_to(path, k=24, published_only=True, rooms=True))
    assert room not in sim.values()
    hits = _rooms(r[4] for r in by_text("phòng khách", k=24, published_only=True, rooms=True))
    assert max(Counter(p for p in hits.values() if p).values()) == 1


def test_staff_on_the_site_see_one_photo_per_room_and_every_photo_in_the_review_page(as_role):
    h = as_role("admin")
    site = client.get("/spaces", params={"review_status": "published", "theo_phong": 1, "limit": 200}, headers=h).json()
    review = client.get("/spaces", params={"review_status": "published", "limit": 200}, headers=h).json()
    assert {r["id"] for r in site} == {r["id"] for r in client.get("/spaces", params={"limit": 200, "theo_phong": 1}).json()}
    assert len(review) > len(site)
    assert len(client.get("/spaces", params={"limit": 200}).json()) == len(review)  # the site's grid groups by project itself
    found = _rooms(r["id"] for r in client.get("/search", params={"q": "phòng khách", "k": 24, "theo_phong": 1}, headers=h).json()["ket_qua"])
    assert max(Counter(p for p in found.values() if p).values()) == 1


def test_tidy_makes_any_model_reply_a_valid_grouping():
    from group_rooms import check, tidy
    ids = [1, 2, 3, 4]
    lone = tidy({"ten": "A", "ids": [1, 2], "dai_dien": 9}, ids)  # one room, bare; cover outside it; 3 and 4 left out
    check("x", lone, set(ids))
    assert lone[0] == {"ten": "A", "ids": [1, 2], "dai_dien": 1} and [r["ids"] for r in lone[1:]] == [[3], [4]]
    wrapped = tidy({"rooms": [{"ids": [1, 1, 2]}, {"ids": [2, 3, "4", 99], "dai_dien": 3}]}, ids)  # repeats, unknown id
    check("x", wrapped, set(ids))
    assert [r["ids"] for r in wrapped] == [[1, 2], [3, 4]]
