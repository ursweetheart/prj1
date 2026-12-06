# Tasks

## 1. Normalizer

- [x] 1.1 `backend/pipeline/materials.py`: `normalize_with(names, vocab, keep)` (pure: underscores to spaces, accent restoration from the accented vocabulary by frequency, `keep` names untouched), `vocabulary(conn)` (accented names with counts from `space.materials`, plus vat_lieu synonyms and value names as `keep`) and `normalize(names, conn)`. Verify with `backend/tests/test_materials.py`: the spec scenarios (codes from the model, accented name with underscores, "da" kept, "inox" kept, idempotent on a second call).

## 2. Write paths and prompt

- [x] 2.1 Call `normalize` in `pipeline/store.save_records` before the UPSERT and in `relabel.py` before its UPDATE. Verify with a test: `save_records` of a record holding `["kinh", "kim_loai"]` stores `["kính", "kim loại"]` when the vocabulary has them.
- [x] 2.2 `PATCH /spaces/{id}`: normalize `materials` before comparing with the stored value. Verify with tests: saving "kinh" on a draft stores "kính"; saving "kinh" on a published photo whose stored value is "kính" is not refused (no change).
- [x] 2.3 `multimodal_classifier.SYSTEM_PROMPT`: add the materials format line (Vietnamese with accents, lowercase, spaces, no codes or underscores). Verify that `system_prompt()` contains it (test).

## 3. Pass over the existing library

- [x] 3.1 `python -m pipeline.materials [--apply]`. The dry run prints id, path, status, old → new. `--apply` updates the changed rows in one transaction, logs `review_log` `edit` with `nguon: chuan_hoa_vat_lieu`, and queues one `cap_nhat_chi_muc` task for the changed published photos. Verify with a test on a temporary photo: the dry run writes nothing, apply changes the row and logs it, and a second apply reports nothing.
- [x] 3.2 Run it on the live database: dry run, review the list, then `--apply`. Verify: `SELECT count(*) FROM space, unnest(materials) m WHERE m LIKE '%\_%'` is 0; photo 13736 carries "Da", "Đá", "Kim loại", "Vải" and "Kính" in `space_gia_tri`; the photo knowledge of photos 32, 39, 72 and 94 no longer contains an underscore after the worker runs.
- [x] 3.3 Rebuild the backend container. Check the review card of `saigon-4` and the public Space page of `luxury/behance_img_20`: both show accented names.

## 4. Report

- [x] 4.1 `docs/bao-cao`: one sentence in the UC12/UC25 description saying that material names are normalized on save. Rebuild the PDF and the Word file, with no LaTeX errors.
