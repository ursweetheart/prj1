# Tasks

## 1. Backend: the rule table

- [x] 1.1 In `backend/api.py` add `EDIT_RULES` and `_may_edit(status, group, user)` (admin passes at once; 409 with the stage and the reopening action; 403 for a missing role); verify with a unit test in `backend/tests/test_stage_editing.py` covering every status × group × role combination listed in the proposal table, admin included
- [x] 1.2 In `PATCH /spaces/{id}` check `nhan` / `chu` on the fields that actually change (and on a hotspot list that differs), and remove the old content-editor clause; verify in `test_stage_editing.py` the publishing-workflow scenarios "Architect fixes a label in draft", "Architect writes the first caption", "Architect and content editor polish together", "Content editor in draft", "Labels closed while editing text", "Lead architect fixes a label during review", "Architect during review", "Unchanged labels sent with a caption"
- [x] 1.3 In `PUT /spaces/{id}/hotspots` check `nhan`; verify the "Published photo" scenario (a lead architect's caption and hotspot changes both refused with 409 naming "Gỡ khỏi website để sửa") and "Admin fixes a published caption"
- [x] 1.4 In `POST /spaces/{id}/suggest-value` check `nhan` on the re-read row (the drafted caption is returned as today); verify the value-suggestions scenario "Suggesting on a closed stage" (AI call stubbed) and that an architect's suggestion in Nháp still returns the drafted caption
- [x] 1.5 Name the exempt paths in one-line comments (`PUT /spaces/tags`, taxonomy merge, value-candidate accept/map); verify the "Tag a published project" scenario passes unchanged

## 2. Backend: re-upload

- [x] 2.1 In `POST /spaces/ingest` refuse a file whose path belongs to a photo not in `draft` / `loai_bo`, unless the uploader is an admin, before writing it, with the stage in `ly_do`; pass `ghi_de: true` in the task when an admin re-uploads over a later stage; verify "Re-upload over a published photo" (image bytes on disk unchanged, other files queued), "Re-upload over a draft", and that an admin's re-upload over a published photo is queued
- [x] 2.2 Add `WHERE space.review_status IN ('draft','loai_bo') OR <ghi_de>` to the UPSERT's `DO UPDATE` in `backend/pipeline/store.py` (the flag comes from the task); verify `save_records` over a published path leaves the row unchanged without the flag and updates it with it, and the discard test still brings `loai_bo` back to `draft`
- [x] 2.3 Update the existing tests that edit photos past Nháp, then run `pytest tests/test_discard.py tests/test_publishing_workflow.py tests/test_review_return.py tests/test_suggest_value_api.py tests/test_hotspot_items.py tests/test_stage_editing.py` in the backend container; verify all pass apart from the three failures already present before this change (intake mock, `working_space` data, room covers)

## 3. Frontend

- [x] 3.1 In `src/api.js` export `EDIT_RULES` and `mayEdit(status, group)` mirroring the server table (true for admins); verify with a small case in `src/api.test.js`
- [x] 3.2 In `src/views/ReviewView.vue`:
  - do not render closed groups at all (label selects, AI label line, suggestion widgets and materials for `nhan`; caption and alt text for `chu`);
  - open the hotspot editor only where `nhan` is open;
  - show "Lưu" only when a group is open;
  - add the one-line stage hint.

  Verify `npx vite build` and `npx vitest run` pass.
- [ ] 3.3 Manual check in the running app:
  - as an architect: a draft card shows labels, materials, hotspots, caption and alt text; on "Chờ biên tập" only caption and alt text;
  - as a content editor: "Chờ biên tập" shows caption and alt text only, and "Nháp" shows no editable field;
  - as a lead architect on "Đã đăng": no editable field is shown;
  - as an admin: every field is shown on every tab;
  - re-uploading a published photo's file is refused with "Đã đăng".

## 4. Report

- [x] 4.1 In `docs/bao-cao/chapters/03-chuong2.tex` update the "Được làm" column of the life-cycle table and BR-04 with what each stage may change (admin exempt), and add "Ảnh ở bước sau Nháp không bị tải lại ghi đè (trừ admin)" to the UC14 rules; rebuild with `latexmk -g main.tex`, verify 0 errors, copy to `Bao-cao-Project1-D3-Studio.pdf`

## Workflow follow-up

- Archive after the manual check, so `publishing-workflow` and `taxonomy/value-suggestions` main specs get the deltas.
- Later cleanup: align `backend/openspec/specs/publishing-console` with the new rule.
