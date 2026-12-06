"""Material names are Vietnamese words, never codes (change normalize-material-names). Throw-away 'test_mat_*' spaces."""
import uuid
from collections import Counter

import psycopg
import pytest

from conftest import client
from pipeline import materials, store
from pipeline.multimodal_classifier import system_prompt
from pipeline.color_extractor import ColorAnalysisResult
from pipeline.schemas import FurnitureDetectionResult, SpaceClassificationResult, SpaceRecord, SpaceSEOMetadata
from pipeline.store import DSN

BY = {"da marble": Counter({"đá marble": 3}), "kim loai ma": Counter({"kim loại mạ": 2}),
      "vai det": Counter({"vải dệt": 5}), "kinh": Counter({"kính": 9}), "da": Counter({"đá": 40, "dá": 1}),
      "kim loai": Counter({"kim loại": 7, "kìm loại": 1})}
KEEP = {"da", "đá", "kính", "kim loại"}


def test_codes_from_the_model():
    got = materials.normalize_with(["da", "da_marble", "kim_loai_ma", "vai_det", "kinh"], BY, KEEP)
    assert got == ["da", "đá marble", "kim loại mạ", "vải dệt", "kính"]


def test_accented_name_with_underscores_and_unknown_word():
    assert materials.normalize_with(["kim_loại_mạ_vàng", "inox", "  ", "Gỗ  tự nhiên"], BY, KEEP) == \
        ["kim loại mạ vàng", "inox", "Gỗ tự nhiên"]


def test_most_frequent_form_wins_and_second_pass_changes_nothing():
    once = materials.normalize_with(["kim_loai"], BY, KEEP)
    assert once == ["kim loại"] and materials.normalize_with(once, BY, KEEP) == once


def test_prompt_states_the_format():
    assert "dấu gạch dưới" in system_prompt() and "da_marble" in system_prompt()


@pytest.fixture
def photo():
    made = []

    def make(status, mats):
        path = f"test_mat_{uuid.uuid4().hex[:6]}/p.jpg"
        with psycopg.connect(DSN) as c:
            made.append(c.execute("INSERT INTO space (relative_path, space_type, design_style, review_status, materials) "
                                  "VALUES (%s, 'phong_khach', 'Japandi', %s, %s) RETURNING id", (path, status, mats)).fetchone()[0])
        return made[-1], path

    yield make
    with psycopg.connect(DSN) as c:
        c.execute("DELETE FROM review_log WHERE space_id = ANY(%s)", (made,))
        c.execute("DELETE FROM hang_doi_tac_vu WHERE loai = 'cap_nhat_chi_muc' AND du_lieu->'space_ids' @> ANY(%s)",
                  ([f"[{i}]" for i in made],))
        c.execute("DELETE FROM space WHERE id = ANY(%s) OR relative_path LIKE 'test_mat_%%'", (made,))


def _one(sql, *a):
    with psycopg.connect(DSN) as c:
        return c.execute(sql, a).fetchone()


def _tags(sid):
    with psycopg.connect(DSN) as c:
        return {r[0] for r in c.execute("SELECT g.ten FROM space_gia_tri sg JOIN gia_tri_phan_loai g ON g.id = sg.gia_tri_id "
                                        "JOIN chieu_phan_loai c ON c.id = g.chieu_id WHERE c.ma_dinh_danh = 'vat_lieu' "
                                        "AND sg.space_id = %s", (sid,))}


def test_save_records_normalizes(photo):
    sid, path = photo("draft", None)
    c = SpaceClassificationResult.model_construct(
        space_type="phong_khach", design_style="Japandi", design_style_confidence=0.9, space_type_confidence=0.9,
        materials=["kinh", "kim_loai"], seo_metadata=SpaceSEOMetadata.model_construct(caption="c", alt_text="a"))
    store.save_records([SpaceRecord(image_path=path, image_name="p.jpg", relative_path=path, classification=c,
                                    color_analysis=ColorAnalysisResult.model_construct(),
                                    furniture_detection=FurnitureDetectionResult(objects=[], counts_by_category={},
                                                                                 inference_time_ms=0))])
    assert _one("SELECT materials FROM space WHERE id = %s", sid)[0] == ["kính", "kim loại"]


def test_patch_normalizes_and_same_value_is_no_change(photo, as_role):
    sid, _ = photo("draft", ["gỗ"])
    lead = as_role("lead_architect")
    assert client.patch(f"/spaces/{sid}", json={"materials": ["kinh", "kim_loai"]}, headers=lead).status_code == 200
    assert _one("SELECT materials FROM space WHERE id = %s", sid)[0] == ["kính", "kim loại"]
    assert _tags(sid) == {"Kính", "Kim loại"}
    pub, _ = photo("published", ["kính"])  # nhãn is closed once published: an unchanged value must not be refused
    assert client.patch(f"/spaces/{pub}", json={"materials": ["kinh"]}, headers=as_role("architect")).status_code == 200


def test_leather_stays_leather(photo, as_role):
    sid, _ = photo("draft", ["gỗ"])
    client.patch(f"/spaces/{sid}", json={"materials": ["da"]}, headers=as_role("architect"))
    assert _one("SELECT materials FROM space WHERE id = %s", sid)[0] == ["da"] and _tags(sid) == {"Da"}


def test_pass_dry_run_apply_and_twice(photo):
    sid, _ = photo("draft", ["da", "da_marble", "kim_loai_ma", "vai_det", "kinh"])
    pub, _ = photo("published", ["kính_cường_lực"])
    with psycopg.connect(DSN) as c:
        dry = {r[0]: r[4] for r in materials.run(c, ids=[sid, pub])}
        c.rollback()
    assert dry[sid][1:] == ["đá marble", "kim loại mạ", "vải dệt", "kính"] and dry[pub] == ["kính cường lực"]
    assert _one("SELECT materials FROM space WHERE id = %s", sid)[0][1] == "da_marble"  # dry run wrote nothing
    with psycopg.connect(DSN) as c:
        materials.run(c, apply=True, ids=[sid, pub])
    assert _one("SELECT materials FROM space WHERE id = %s", sid)[0] == ["da", "đá marble", "kim loại mạ", "vải dệt", "kính"]
    assert _tags(sid) == {"Da", "Đá", "Kim loại", "Vải", "Kính"}
    log = _one("SELECT detail FROM review_log WHERE space_id = %s AND action = 'edit'", sid)[0]
    assert log["nguon"] == "chuan_hoa_vat_lieu" and log["from"]["materials"][1] == "da_marble"
    assert _one("SELECT count(*) FROM hang_doi_tac_vu WHERE loai = 'cap_nhat_chi_muc' AND du_lieu->'space_ids' @> %s::jsonb",
                f"[{pub}]")[0] == 1
    with psycopg.connect(DSN) as c:
        assert materials.run(c, apply=True, ids=[sid, pub]) == []
