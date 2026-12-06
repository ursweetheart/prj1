"""Discarding a draft uploaded by mistake, and restoring it (change discard-draft-photos). Throw-away 'test_dc_*'
spaces, removed afterwards."""
import logging
import uuid

import psycopg
import pytest

from conftest import client
from pipeline import store
from pipeline.color_extractor import ColorAnalysisResult
from pipeline.schemas import FurnitureDetectionResult, SpaceRecord
from pipeline.store import DSN

REASON = "Ảnh mặt tiền, tải nhầm"


def _q(sql, *args):
    with psycopg.connect(DSN) as c:
        return c.execute(sql, args).fetchall()


@pytest.fixture
def photos():
    made = []

    def make(status="draft", n=1):
        ids = []
        with psycopg.connect(DSN) as c:
            for _ in range(n):
                path = f"test_dc_{uuid.uuid4().hex[:6]}/{uuid.uuid4().hex[:4]}.jpg"
                ids.append(c.execute("INSERT INTO space (relative_path, space_type, design_style, review_status) VALUES "
                                     "(%s, 'phong_khach', 'Japandi', %s) RETURNING id", (path, status)).fetchone()[0])
        made.extend(ids)
        return ids

    yield make
    with psycopg.connect(DSN) as c:
        c.execute("DELETE FROM review_log WHERE space_id = ANY(%s)", (made,))
        c.execute("DELETE FROM space WHERE id = ANY(%s)", (made,))


def _st(sid):
    return _q("SELECT review_status, ly_do_duyet FROM space WHERE id = %s", sid)[0]


def _post(action, ids, headers, reason=REASON):
    return client.post(f"/spaces/{action}", json={"space_ids": ids, "ly_do": reason}, headers=headers)


def test_architect_discards_and_restores(photos, as_role):
    arch = as_role("architect")
    a, b = photos(n=2)
    r = _post("discard", [a, b], arch)
    assert r.status_code == 200 and r.json() == {"moved": [a, b], "status": "loai_bo"}
    st, shown = _st(a)
    assert st == "loai_bo" and shown["loai"] == "loai_bo" and shown["ly_do"] == REASON
    action, detail = _q("SELECT action, detail FROM review_log WHERE space_id = %s ORDER BY id DESC LIMIT 1", a)[0]
    assert action == "discard" and detail["from"] == "draft" and detail["to"] == "loai_bo" and detail["reason"] == REASON
    listed = {s["id"] for s in client.get("/spaces", params={"review_status": "loai_bo", "limit": 200}, headers=arch).json()}
    assert {a, b} <= listed
    assert _post("restore", [a], arch, "Loại nhầm, ảnh đúng dự án").json()["status"] == "draft"
    assert _q("SELECT review_status, space_type, design_style FROM space WHERE id = %s", a)[0] == ("draft", "phong_khach", "Japandi")


def test_rules(photos, as_role):
    lead = as_role("lead_architect")
    draft, editing = photos(), photos("editing")
    r = _post("discard", draft + editing, lead)
    assert r.status_code == 409 and str(editing[0]) in r.text
    assert _st(draft[0])[0] == "draft"
    assert _post("discard", draft, lead, reason="sai").status_code == 422
    assert _post("discard", draft, as_role("content")).status_code == 403
    assert _post("discard", draft, {}).status_code == 401
    assert _post("restore", draft, lead).status_code == 409  # only discarded photos are restored


def test_internal_photo_discarded_by_lead_only(photos, as_role):
    internal = photos("noi_bo")
    for role in ("architect", "content"):
        assert _post("discard", internal, as_role(role)).status_code == 403
    assert _st(internal[0])[0] == "noi_bo"
    draft = photos()
    assert _post("discard", draft + internal, as_role("architect")).status_code == 403  # all or nothing
    assert _st(draft[0])[0] == "draft"
    r = _post("discard", internal, as_role("lead_architect"))
    assert r.status_code == 200 and _st(internal[0])[0] == "loai_bo"
    action, detail = _q("SELECT action, detail FROM review_log WHERE space_id = %s ORDER BY id DESC LIMIT 1", internal[0])[0]
    assert action == "discard" and detail["from"] == "noi_bo"
    assert _post("restore", internal, as_role("architect")).status_code == 200 and _st(internal[0])[0] == "draft"


def test_discarded_is_final_and_never_public(photos, as_role):
    admin = as_role("admin")
    sid = photos()[0]
    _post("discard", [sid], admin)
    r = client.patch(f"/spaces/{sid}", json={"advance": True}, headers=admin)
    assert r.status_code == 409 and _st(sid)[0] == "loai_bo"
    assert client.post("/spaces/advance", json={"space_ids": [sid]}, headers=admin).status_code == 409
    assert client.get("/spaces", params={"review_status": "loai_bo", "limit": 200}).json() == []
    assert client.get(f"/spaces/{sid}").status_code == 404


def _record(path):
    return SpaceRecord(image_path=path, image_name=path.rsplit("/", 1)[1], relative_path=path,
                       color_analysis=ColorAnalysisResult.model_construct(),
                       furniture_detection=FurnitureDetectionResult(objects=[], counts_by_category={}, inference_time_ms=0))


def test_reupload_brings_back_only_discarded(photos, as_role):
    gone, live = photos(), photos("published")
    _post("discard", gone, as_role("architect"))
    paths = dict(_q("SELECT id, relative_path FROM space WHERE id = ANY(%s)", gone + live))
    store.save_records([_record(paths[gone[0]]), _record(paths[live[0]])])
    assert _st(gone[0]) == ("draft", None)
    assert _st(live[0])[0] == "published"


def test_uploader_told(photos, as_role, monkeypatch, caplog):
    monkeypatch.delenv("D3_SMTP_HOST", raising=False)
    sid = photos()[0]
    with caplog.at_level(logging.INFO, logger="d3.review"):
        assert _post("discard", [sid], as_role("architect")).status_code == 200  # TestClient runs the notice task
    assert "Loại bỏ" in caplog.text and REASON in caplog.text
