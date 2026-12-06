# Tasks

## 1. Backend: discard and restore

- [x] 1.1 In `backend/api.py` add `BACK["discard"] = ({"draft"}, "loai_bo", "loai_bo", "discard")` and `BACK["restore"] = ({"loai_bo"}, "draft", "khoi_phuc", "restore")`, and `"loai_bo": "Đã loại bỏ"` to `STATUS_VI`; verify `python -c "import api"` from `backend/` succeeds
- [x] 1.2 Add `POST /spaces/discard` and `POST /spaces/restore` with `require(*STAFF)`, both calling `_move_back` with the existing `MoveBack` body; verify they appear in `/docs`
- [x] 1.3 In `backend/pipeline/notify.py` add `loai_bo: "Loại bỏ (tải nhầm)"` and `khoi_phuc: "Khôi phục về nháp"` to `KIND_VI`; verify a discard writes a server-log line naming the photo and reason
- [x] 1.4 Write `backend/tests/test_discard.py` (throw-away `test_dc_*` spaces) covering each scenario in the `photo-review` delta:
  - an architect discards a draft;
  - a mixed selection is refused, with the photo named;
  - a short reason gets 422;
  - a content editor gets 403, anonymous gets 401;
  - restore works;
  - advancing a discarded photo gets 409;
  - the review log entry is written;
  - an anonymous `GET /spaces?review_status=loai_bo` is empty.

  Verify `pytest backend/tests/test_discard.py` passes.

## 2. Backend: re-upload brings a discarded photo back

- [x] 2.1 In `backend/pipeline/store.py` UPSERT, set `review_status` to `draft` and clear `ly_do_duyet` only when the existing row is `loai_bo`; keep the comment about every other status being untouched; verify with a test in `test_discard.py` that saves a record over a discarded path and reads `draft`, and that the same save over a `published` path keeps `published`
- [x] 2.2 Run the existing review and ingest tests (`pytest backend/tests/test_unpublish.py backend/tests -k "review or ingest or return"`) and verify nothing regressed

## 3. Frontend: buttons and tab

- [x] 3.1 In `src/api.js` add `loai_bo: 'Đã loại bỏ'` to `STATUS_VI`, and `discardSpaces(ids, lyDo)` / `restoreSpaces(ids, lyDo)` posting to the new endpoints; verify `npx vitest run src/api.test.js` passes
- [x] 3.2 In `src/views/ReviewView.vue` add `discard` and `restore` to `ACTION_VI` and `CALL`:
  - on "Nháp", a per-card "Loại bỏ" button and a bulk "Loại bỏ N mục" for staff;
  - on "Đã loại bỏ", a "Khôi phục" button;
  - add `loai_bo: 'Đã loại bỏ'` and `khoi_phuc: 'Khôi phục'` to `REASON_VI` so the card shows the reason.

  Verify `npx vite build` succeeds.
- [ ] 3.3 Manual check in the running app as an architect:
  - discard a demo upload (e.g. `khong-phai-noi-that/mat-tien-nha.png`) with a reason;
  - see it on "Đã loại bỏ" with the reason;
  - restore it and see it back in "Nháp".

## 4. Discard from Lưu nội bộ

- [x] 4.1 `discard` also accepts `noi_bo`, for lead architects and admins only (`APPROVER_SOURCES` in `_move_back`, 403 for others, all or nothing); a "Loại bỏ" button on "Lưu nội bộ" cards next to "Mở lại"; dialog and notice say "Loại bỏ" without "tải nhầm"; verified by `test_internal_photo_discarded_by_lead_only`

## 5. Report

- [x] 5.1 In `docs/bao-cao/chapters/03-chuong2.tex` add the alternative flow "1a. Ảnh tải nhầm: KTS chọn Loại bỏ kèm lý do; ảnh sang Đã loại bỏ, có thể Khôi phục về Nháp." to the UC14 table; rebuild with `latexmk -g main.tex` and verify 0 errors, then copy `build/main.pdf` to `Bao-cao-Project1-D3-Studio.pdf`

## Workflow follow-up

- Archive the change after the manual check, so `openspec/specs/photo-review/spec.md` gets the new requirements.
