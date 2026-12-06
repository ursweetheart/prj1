"""Each stage opens only its own work (change stage-scoped-editing). Throw-away 'test_se_*' spaces and upload folders,
removed afterwards."""
import shutil
import uuid

import psycopg
import pytest
from fastapi import HTTPException
from psycopg.types.json import Jsonb

import api
from conftest import client
from pipeline import intake, store
from pipeline.color_extractor import ColorAnalysisResult
from pipeline.schemas import FurnitureDetectionResult, SpaceRecord
from pipeline.store import DSN

ROLES = ("architect", "content", "lead_architect", "admin")
STATUSES = ("draft", "editing", "in_review", "approved", "cleared", "published", "noi_bo", "loai_bo")
OPEN = {  # written out again on purpose: the test must not read api.EDIT_RULES
    ("draft", "nhan"): {"architect", "lead_architect"}, ("draft", "chu"): {"architect", "lead_architect"},
    ("editing", "chu"): {"content", "architect", "lead_architect"},
    ("in_review", "nhan"): {"lead_architect"}, ("in_review", "chu"): {"content", "lead_architect"},
}
HOTSPOTS = {"objects": [{"label": "sofa", "label_vi": "Sofa", "hotspot_anchor": [0.5, 0.5]}]}


def _q(sql, *args):
    with psycopg.connect(DSN) as c:
        return c.execute(sql, args).fetchall()


@pytest.fixture
def photos():
    made, folders = [], []

    def make(status, path=None):
        path = path or f"test_se_{uuid.uuid4().hex[:6]}/{uuid.uuid4().hex[:4]}.jpg"
        with psycopg.connect(DSN) as c:
            sid = c.execute("INSERT INTO space (relative_path, space_type, design_style, review_status, caption, alt_text, "
                            "hotspots) VALUES (%s, 'phong_khach', 'Japandi', %s, 'Phòng khách gỗ', 'Phòng khách', %s) "
                            "RETURNING id", (path, status, Jsonb(HOTSPOTS))).fetchone()[0]
        made.append(sid)
        return sid

    make.folders = folders
    yield make
    with psycopg.connect(DSN) as c:
        c.execute("DELETE FROM review_log WHERE space_id = ANY(%s) OR space_id IN "
                  "(SELECT id FROM space WHERE relative_path LIKE 'test_se_%%')", (made,))
        c.execute("DELETE FROM nhan_bi_sua WHERE space_id = ANY(%s)", (made,))
        c.execute("DELETE FROM space WHERE id = ANY(%s) OR relative_path LIKE 'test_se_%%'", (made,))
        c.execute("DELETE FROM hang_doi_tac_vu WHERE loai = 'test_se_ingest'")
    for f in folders:
        shutil.rmtree(api.IMG_DIR / f, ignore_errors=True)


def _patch(sid, body, h):
    return client.patch(f"/spaces/{sid}", json=body, headers=h)


def _row(sid):
    return _q("SELECT design_style, caption, hotspots FROM space WHERE id = %s", sid)[0]


# ── 1.1 the rule table ──────────────────────────────────────────────────────────
@pytest.mark.parametrize("status", STATUSES)
@pytest.mark.parametrize("group", ("nhan", "chu"))
@pytest.mark.parametrize("role", ROLES)
def test_rule_table(status, group, role):
    roles = OPEN.get((status, group), set())
    try:
        api._may_edit(status, group, {"role": role})
        got = 200
    except HTTPException as e:
        got = e.status_code
    assert got == (200 if role == "admin" or role in roles else 403 if roles else 409)


# ── 1.2 PATCH ───────────────────────────────────────────────────────────────────
def test_draft_architect_labels_and_first_caption(photos, as_role):
    sid = photos("draft")
    r = _patch(sid, {"design_style": "Hien_dai", "caption": "Phòng khách hiện đại, gỗ sáng"}, as_role("architect"))
    assert r.status_code == 200 and _row(sid)[:2] == ("Hien_dai", "Phòng khách hiện đại, gỗ sáng")
    assert _patch(sid, {"caption": "NV sửa"}, as_role("content")).status_code == 403
    assert _row(sid)[1] == "Phòng khách hiện đại, gỗ sáng"


def test_editing_text_together_labels_closed(photos, as_role):
    sid = photos("editing")
    assert _patch(sid, {"caption": "Bản của KTS"}, as_role("architect")).status_code == 200
    assert _patch(sid, {"caption": "Bản của NV nội dung"}, as_role("content")).status_code == 200
    assert [d["to"]["caption"] for (d,) in _q("SELECT detail FROM review_log WHERE space_id = %s AND action = 'edit' "
                                              "ORDER BY id", sid)] == ["Bản của KTS", "Bản của NV nội dung"]
    r = _patch(sid, {"space_type": "phong_ngu_master"}, as_role("lead_architect"))
    assert r.status_code == 409 and "Chờ biên tập" in r.text and "Trả về nháp" in r.text
    # the card sends the unchanged labels along with the caption: only real changes are checked
    r = _patch(sid, {"space_type": "phong_khach", "design_style": "Japandi", "caption": "Bản cuối"}, as_role("content"))
    assert r.status_code == 200 and _row(sid)[1] == "Bản cuối"


def test_in_review_lead_fixes_labels_architect_cannot(photos, as_role):
    sid = photos("in_review")
    assert _patch(sid, {"design_style": "Hien_dai"}, as_role("lead_architect")).status_code == 200
    assert _patch(sid, {"materials": ["gỗ sồi"]}, as_role("architect")).status_code == 403
    assert _patch(sid, {"caption": "NV chỉnh khi duyệt"}, as_role("content")).status_code == 200


def test_published_closed_to_all_but_admin(photos, as_role):
    sid = photos("published")
    lead = as_role("lead_architect")
    r = _patch(sid, {"caption": "Sửa thẳng trên web"}, lead)
    assert r.status_code == 409 and "Gỡ khỏi website để sửa" in r.text
    r = _patch(sid, {"hotspots": [{"index": 0, "label_vi": "Ghế sofa"}]}, lead)
    assert r.status_code == 409 and _row(sid)[2] == HOTSPOTS
    assert _patch(sid, {"caption": "Phòng khách gỗ"}, lead).status_code == 200  # unchanged: nothing to refuse
    admin = as_role("admin")
    assert _patch(sid, {"caption": "Admin sửa"}, admin).status_code == 200 and _row(sid)[1] == "Admin sửa"
    (d,), = _q("SELECT detail FROM review_log WHERE space_id = %s AND action = 'edit' ORDER BY id DESC LIMIT 1", sid)
    assert d["from"]["caption"] == "Phòng khách gỗ" and d["to"]["caption"] == "Admin sửa"


def test_other_final_stages_name_their_way_back(photos, as_role):
    lead = as_role("lead_architect")
    for status, way in (("approved", "Trả về nháp"), ("noi_bo", "Mở lại"), ("loai_bo", "Khôi phục")):
        r = _patch(photos(status), {"design_style": "Hien_dai"}, lead)
        assert r.status_code == 409 and way in r.text


# ── 1.3 hotspot editor ──────────────────────────────────────────────────────────
def test_hotspot_editor_follows_the_stage(photos, as_role):
    pub = photos("published")
    assert client.put(f"/spaces/{pub}/hotspots", json={"hotspots": []}, headers=as_role("lead_architect")).status_code == 409
    assert _row(pub)[2] == HOTSPOTS
    assert client.put(f"/spaces/{pub}/hotspots", json={"hotspots": []}, headers=as_role("admin")).status_code == 200
    draft = photos("draft")
    assert client.put(f"/spaces/{draft}/hotspots", json={"hotspots": []}, headers=as_role("architect")).status_code == 200


# ── 1.4 suggesting a value ──────────────────────────────────────────────────────
def test_suggest_only_where_labels_are_open(photos, as_role, monkeypatch):
    from pipeline import vertex
    monkeypatch.setattr(vertex, "available", lambda: False)  # no AI call either way
    sid = photos("editing")
    r = client.post(f"/spaces/{sid}/suggest-value", json={"chieu": "phong_cach", "text": "Tse Brutalist kappa"},
                    headers=as_role("architect"))
    assert r.status_code == 409
    assert not _q("SELECT 1 FROM ung_vien_phan_loai WHERE ten_de_xuat ILIKE 'tse brutalist kappa'")


# ── 1.5 project tags stay open ──────────────────────────────────────────────────
def test_project_tags_open_on_published(photos, as_role):
    folder = f"test_se_{uuid.uuid4().hex[:6]}"
    sid = photos("published", f"{folder}/a.jpg")
    value = _q("SELECT v.ma_dinh_danh FROM gia_tri_phan_loai v JOIN chieu_phan_loai d ON d.id = v.chieu_id "
               "WHERE d.ma_dinh_danh = 'loai_cong_trinh' ORDER BY v.id LIMIT 1")[0][0]
    r = client.put("/spaces/tags", json={"project": folder, "dimension": "loai_cong_trinh", "values": [value]},
                   headers=as_role("architect"))
    assert r.status_code == 200
    assert _q("SELECT count(*) FROM space_gia_tri sg JOIN gia_tri_phan_loai v ON v.id = sg.gia_tri_id "
              "WHERE sg.space_id = %s AND v.ma_dinh_danh = %s", sid, value)[0][0] == 1


# ── 2.1 / 2.2 re-upload ─────────────────────────────────────────────────────────
@pytest.fixture
def upload(photos, monkeypatch):
    monkeypatch.setattr(api, "INGEST_KIND", "test_se_ingest")
    monkeypatch.setitem(intake.HANDLERS, "test_se_ingest", lambda conn, task, ctx: None)
    folder = api.project_folder(f"test_se_{uuid.uuid4().hex[:6]}")
    photos.folders.append(folder)
    (api.IMG_DIR / folder).mkdir(parents=True, exist_ok=True)

    def send(names, h):
        files = [("files", (n, b"new", "image/jpeg")) for n in names]
        return client.post("/spaces/ingest", files=files, data={"project": folder}, headers=h).json()
    send.folder = folder
    return send


def test_reupload_refuses_a_published_photo(photos, upload, as_role):
    pub = upload.folder + "/a.jpg"
    photos("published", pub)
    (api.IMG_DIR / pub).write_bytes(b"old")
    photos("draft", upload.folder + "/b.jpg")
    out = upload(["a.jpg", "b.jpg", "c.jpg"], as_role("architect"))
    assert [f["name"] for f in out["refused"]] == ["a.jpg"] and "Đã đăng" in out["refused"][0]["ly_do"]
    assert (api.IMG_DIR / pub).read_bytes() == b"old"
    assert sorted(t["relative_path"].rsplit("/", 1)[1] for t in out["tasks"]) == ["b.jpg", "c.jpg"]


def test_admin_reupload_over_published_is_flagged(photos, upload, as_role):
    photos("published", upload.folder + "/a.jpg")
    out = upload(["a.jpg"], as_role("admin"))
    assert not out["refused"] and len(out["tasks"]) == 1
    (data,), = _q("SELECT du_lieu FROM hang_doi_tac_vu WHERE id = %s", out["tasks"][0]["id"])
    assert data["ghi_de"] is True


def _record(path):
    return SpaceRecord(image_path=path, image_name=path.rsplit("/", 1)[1], relative_path=path,
                       color_analysis=ColorAnalysisResult.model_construct(),
                       furniture_detection=FurnitureDetectionResult(objects=[], counts_by_category={}, inference_time_ms=0))


def test_queue_save_keeps_a_photo_past_draft(photos):
    path = f"test_se_{uuid.uuid4().hex[:6]}/p.jpg"
    photos("published", path)
    store.save_records([_record(path)], overwrite=False)
    assert _q("SELECT caption, review_status FROM space WHERE relative_path = %s", path)[0] == ("Phòng khách gỗ", "published")
    store.save_records([_record(path)], overwrite=True)  # an admin's re-upload, or the library scripts
    assert _q("SELECT caption, review_status FROM space WHERE relative_path = %s", path)[0] == (None, "published")
