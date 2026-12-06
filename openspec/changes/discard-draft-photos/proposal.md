# Proposal

## Why

A photo uploaded by mistake can never leave the review queue. It might be the wrong project, a façade or a text image (UC12 does not check that a photo shows an interior), or a duplicate. Every backward path starts later in the flow:
- "Trả về nháp" starts from "Chờ biên tập" or later;
- "Lưu nội bộ" starts from "Đã duyệt" or later;
- "Gỡ khỏi website" starts from "Đã đăng".

A "Nháp" card offers only "Lưu" and "Chuyển sang «Chờ biên tập»". The only way out is deleting the row by hand in the database, which leaves no record. The architect who made the mistake should be able to fix it, and the fix should be undoable and logged.

## What Changes

- **"Loại bỏ" (discard) on the "Nháp" tab.** It is available for one photo or a selection, all or nothing, always with a reason of 5–500 characters, for every staff role (architect, lead architect, admin).
  - The photo moves to a new status, **"Đã loại bỏ"** (`loai_bo`).
  - Nothing is deleted: no row, no image file, no log entry.
  - Only drafts can be discarded. A selection containing any other status is refused, and the error names that photo.
- **A new "Đã loại bỏ" tab** lists discarded photos with the reason, who discarded them and when. **"Khôi phục" (restore)** sends a photo back to "Nháp" with a reason, for the same staff roles.
- **The same guarantees as the other backward paths:**
  - every discard and restore is written to the review log;
  - the reason is shown on the card until the photo moves on;
  - the uploader is told.
- **Re-uploading the same file brings a discarded photo back to "Nháp".** An upload is a deliberate act, so the photo should not silently land in a hidden tab. Every other status keeps today's rule: a re-upload never changes the status.
- **The public side is unchanged.** Every public query already reads only published photos, so a discarded photo, which was a draft, was never public.
- **Report:** the UC14 specification gets an alternative flow "1a. Ảnh tải nhầm: KTS loại bỏ kèm lý do; có thể khôi phục".

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `photo-review`: added requirements for discarding a draft, restoring a discarded photo, who may do each, and what a re-upload does to a discarded photo. Existing requirements are unchanged. Return, keep-internal and reopen stay limited to the lead architect and admin.

## Impact

- **Backend:**
  - `backend/api.py`: two new `BACK` entries (`discard`, `restore`), `POST /spaces/discard` and `POST /spaces/restore` (STAFF), and the `loai_bo` label in `STATUS_VI`;
  - `backend/pipeline/notify.py`: wording for the two new reason kinds;
  - `backend/pipeline/store.py`: the ingest UPSERT resets `loai_bo` to `draft`;
  - new `backend/tests/test_discard.py`.
- **Frontend:**
  - `src/api.js`: `discardSpaces`, `restoreSpaces`, and the `loai_bo` label;
  - `src/views/ReviewView.vue`: a "Loại bỏ" button per card and for a selection on "Nháp", and "Khôi phục" on the new tab, through the existing reason dialog.
- **No schema change.** It uses `review_status` (text), `ly_do_duyet` and `review_log`.
- **Report:** `docs/bao-cao/chapters/03-chuong2.tex` (UC14 alternative flows), then rebuild the PDF.
- **Out of scope:**
  - permanently deleting a photo and its files;
  - automatically purging old discarded photos;
  - restricting a discard to the photo's own uploader.
