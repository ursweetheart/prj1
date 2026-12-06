# Design

## Context

Edits reach a photo through three endpoints:
- `PATCH /spaces/{id}`: labels, materials, caption, alt text, and the hotspot keep/rename list;
- `PUT /spaces/{id}/hotspots`: the hotspot editor;
- `POST /spaces/{id}/suggest-value`: sets the label to "Khác" and may return a drafted caption.

Today the only stage rule sits inside `PATCH`: content editors are limited to caption and alt text, in `editing` / `in_review`. Everything else depends on the role alone (`require(*STAFF)`).

`POST /spaces/ingest` writes the file to disk **before** queueing, and the worker's UPSERT overwrites the row whatever its status. The only exception, added by discard-draft-photos, is `loai_bo`, which goes back to `draft`.

The review card already sends the whole editable set on "Lưu". The server only writes the fields whose values differ (`changes`).

## Goals / Non-Goals

**Goals:**
- One rule table, read by every edit path, so a new path cannot forget the rule.
- The server is the authority. The UI only mirrors the table so that closed fields are not offered.

**Non-Goals:**
- Locking project tags.
- Locking taxonomy-wide operations.
- Pixel editing.
- Changing who may advance (`ADVANCE_ROLES` is untouched).

## Decisions

1. **One table: `EDIT_RULES[status][group] -> roles`** in `api.py`, with two groups:
   - `nhan`: `space_type`, `design_style`, `materials`, hotspots, suggest-value;
   - `chu`: `caption`, `alt_text`.

   Rows:
   - `draft`: `{nhan: {architect, lead_architect}, chu: {architect, lead_architect}}` (the architect writes the first caption)
   - `editing`: `{chu: {content, architect, lead_architect}}` (content editor and architect polish it together)
   - `in_review`: `{nhan: {lead_architect}, chu: {content, lead_architect}}`
   - any other status: nothing

   Admin is not in the table: `_may_edit(status, group, user)` returns at once for `admin`, then raises 409 when the group is closed at that status and 403 when the role is missing. Keeping admin out of the rows (rather than adding it to every row and to the empty ones) makes the exemption one visible line.

   Alternative considered: a decorator per endpoint. Rejected because the group depends on which fields changed, which only the handler knows.

2. **Check only real changes.** `PATCH` computes `changes` and the hotspot diff first, then checks the groups touched.
   - This keeps the card's "send everything" save working.
   - A no-op save on a locked photo succeeds and writes nothing. That is harmless and avoids errors on a plain click.

   The old content-editor clause becomes a special case of the table and is removed. Its 403 message is kept for the role case.

3. **409 vs 403.** 409 means "not at this stage, here is how to reopen it"; 403 means "not your job". The 409 message is built from `STATUS_VI`, plus:
   - "Gỡ khỏi website để sửa" for `published`;
   - "Mở lại" for `noi_bo`;
   - "Khôi phục" for `loai_bo`;
   - "Trả về nháp" for every other status.

   Using 409 rather than 403 tells the UI that a workflow action would unlock the field, not a different account.

4. **Re-upload is refused in the endpoint, before writing.** For each file, `ingest` looks up `space.review_status` by `relative_path`:
   - if the row exists, its status is not `draft` / `loai_bo`, and the uploader is not an admin, the file goes to `refused` with the stage and the reason, and nothing is written;
   - checking in the worker instead would be too late, because the original on disk would already be replaced.

   The worker cannot tell an admin re-upload from a race, so instead of a status filter in the UPSERT the task carries `ghi_de: true` when the endpoint accepted an admin's re-upload over a later stage. The UPSERT's `DO UPDATE` gets `WHERE space.review_status IN ('draft','loai_bo') OR <ghi_de>`. This closes the race where a photo advances between upload and processing. In that case the row is not touched, but the file has been replaced; see Risks.

5. **Suggest-value** checks group `nhan` at the photo's current status (inside the existing `FOR UPDATE` re-read). The drafted caption needs no extra rule: wherever `nhan` is open to a role (draft for architects and lead architects, review for lead architects), `chu` is open to it too, so the card can keep offering it.

6. **Exempt paths, named in code comments:**
   - taxonomy merge (`taxonomy_admin.merge`) and value-candidate accept/map (`value_suggest`): an approver's decision about the vocabulary must reach every photo carrying the value;
   - `PUT /spaces/tags`: project tags, by the user's decision;
   - the admin scripts.

7. **UI mirror.**
   - `src/api.js` exports the same table as `EDIT_RULES`, with a `mayEdit(status, group)` helper that returns true for admins.
   - The card does not render closed groups at all: the label selects, the AI label line, the suggestion widgets and materials for `nhan`; caption and alt text for `chu`. The thumbnail's hotspot button is disabled outside open stages (the thumbnail itself stays, since the photo is the subject of every stage). Hiding beats read-only here: each role sees only its job and the card stays short.
   - "Lưu" shows only when the user may edit at least one group.
   - A one-line hint per stage ("Bước này: kiểm tra nhãn", "Bước này: viết mô tả và alt text", …).

## Risks / Trade-offs

- **[A file uploaded while its draft is advanced in another tab replaces the original on disk, while the row stays as approved]** → The window is seconds, and the endpoint check catches nearly all cases. Writing to a temporary name and renaming in the worker would close it, but it is not worth the complexity now. This is noted as a limit.
- **[Admins bypass the stage rule, so an admin edit on a published photo goes live without review]** → It is deliberate (highest role, demos) and every edit is in the review log with before and after. A four-eyes rule is out of scope.
- **[A closed field is hidden, so a content editor writing a caption cannot see the labels]** → The photo is on the card, the architect wrote the first caption from the labels and can still edit the caption in "Chờ biên tập" alongside the content editor. Wrong labels are the lead architect's call in "Chờ duyệt".
- **[Two people edit the same caption in "Chờ biên tập"]** → The PATCH row lock serialises saves; the last save wins and both are in the review log with before and after. Live co-editing is out of scope.
- **[A lead architect can no longer fix a typo on a published photo directly]** → That is the point. "Gỡ khỏi website để sửa" then re-approving takes five clicks, and the client's consent stays meaningful.
- **[Existing tests edit photos in later stages]** → They are updated in the tasks. Tests that set up published photos through SQL and then PATCH them must move to drafts or expect 409.
- **[`backend/openspec/specs/publishing-console` contradicts the new rule]** → That spec root is the older backend one and is not part of this change's root. It is listed for a later cleanup.

## Migration Plan

- No data migration: the rules apply to current statuses as they are.
- Deploy backend and frontend together. An old frontend would show editable fields and then get 409 with a clear message, which is safe.
- Rollback: revert the commit. No data was changed by the rule itself.
