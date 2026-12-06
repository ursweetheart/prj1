# Proposal

## Why

Each review stage has one job:
- Nháp: the architect checks the labels and writes the first caption (they know the project best).
- Chờ biên tập: the content editor polishes the caption and alt text, together with the architect.
- Chờ duyệt: the lead architect reviews everything.
- Đã duyệt and later: nobody edits; the client's consent and the publication are about what was approved.

The code does not follow this. Only the content editor is limited by stage. Architects, lead architects and admins can change labels, materials, caption, alt text and hotspots at **every** stage, published photos included, and the change goes live without review. Re-uploading a file with the same name overwrites the photo and its AI labels at every stage too, a published one included.

What the client agreed to publish can therefore differ from what is on the site.

## What Changes

- **Each stage opens only its own work.** The rule applies to architects, content editors and lead architects. **Admins are exempt:** as the highest role they may change every field at every stage (and re-upload over any photo), which also keeps demos simple. Every admin change is still written to the review log.

  | Stage | Labels (room type, style), materials, hotspots, suggesting a new value | Caption, alt text |
  |---|---|---|
  | Nháp | architect, lead architect | architect, lead architect |
  | Chờ biên tập | nobody | content editor, architect, lead architect |
  | Chờ duyệt | lead architect | content editor, lead architect |
  | Đã duyệt, Đã xác nhận quyền, Đã đăng, Lưu nội bộ, Đã loại bỏ | nobody | nobody |
  | (any stage) | admin | admin |

  - A field that is closed at the photo's stage is refused with 409, and the message names the stage and the way to edit it ("Trả về nháp" / "Gỡ khỏi website để sửa").
  - A field that is open at the stage but not to the caller's role is refused with 403.
  - Only fields that actually change are checked, so saving a card that sends unchanged labels along with a new caption still works.
- **The review card shows only the stage's work.** Fields closed to the viewer at the photo's stage are not shown at all, including the AI label line, the materials, the caption and alt text, and the hotspot editor. The card keeps the photo, its path, the reason line and the stage's buttons, plus a short line saying what the stage is for. An admin sees every field at every stage.
- **Project tags stay open at every stage.** "Loại công trình" and "Mức đầu tư" describe the project, not the photo. They keep their current behaviour and are still logged.
- **Re-upload only replaces a photo that is still a draft** (admins excepted). A file whose path matches a photo in any later stage is refused for that file alone, before anything is written, with the photo's stage and what to do. A new path, a draft, or a discarded photo (which comes back to Nháp, as today) is accepted.
- **Report:** the life-cycle table and the UC14 specification state what each stage may change.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `publishing-workflow`: added requirements for what each stage lets each role change, and for re-uploading over a photo past Nháp.
- `taxonomy/value-suggestions`: "Who Can Suggest" (open where labels are open at the photo's stage). The AI caption redraft is unchanged: whoever may suggest a value at a stage may also edit the caption there, so the card keeps offering it.

## Impact

- **Backend:**
  - `backend/api.py`: one stage/field rule table checked in `PATCH /spaces/{id}`, `PUT /spaces/{id}/hotspots` and `POST /spaces/{id}/suggest-value`; the content-editor special case is folded into it;
  - `POST /spaces/ingest`: per-file refusal when the existing photo is past Nháp;
  - new `backend/tests/test_stage_editing.py`; existing tests that edit photos in later stages are updated.
- **Frontend:** `src/views/ReviewView.vue` and `src/api.js` (the same rule table, for display only; the server decides).
- **No schema change.**
- **Unchanged and exempt:**
  - taxonomy-level operations by an approver (merging values, accepting or mapping a suggested value) still update every photo that carries the value, whatever its stage;
  - the admin scripts (`rebuild_hotspots`, `sync_projects`).
- **Known conflict:** `backend/openspec/specs/publishing-console` (the older backend spec root) still describes staff editing every field. It is noted in design.md, not edited here.
- **Out of scope:** editing the image itself (blur, crop); a four-eyes rule on approval.
