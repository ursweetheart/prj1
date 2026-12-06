# Design

## Context

The review flow is a state machine on `space.review_status`. That column is plain `text` with no CHECK constraint (`backend/schema.sql:15`). Forward moves go through `NEXT` and `_advance` in `backend/api.py`. Backward moves go through one table, `BACK`, which maps an action to (allowed sources, target, reason kind, log action), and one function, `_move_back`. That function:
- locks the selected rows with `FOR UPDATE`;
- refuses the whole selection if any photo is in the wrong status;
- writes `ly_do_duyet` and `review_log`;
- removes `space_text` when the source was `published`;
- queues the uploader notice.

The endpoints that use it today (`/spaces/return`, `/keep-internal`, `/reopen`, `/unpublish`) are all limited to `APPROVERS`.

Public queries read only `review_status = 'published'`. `GET /spaces` maps any other status to "none" for non-staff callers.

On re-ingest, the UPSERT in `backend/pipeline/store.py` deliberately never touches `review_status`.

## Goals / Non-Goals

**Goals:**
- A draft can leave the queue in one click with a reason. Nothing is lost, and the step can be undone.
- Reuse `BACK` / `_move_back` so that discard and restore get the same guarantees as the other backward paths for free.

**Non-Goals:**
- Hard delete (row and files).
- A retention job.
- Ownership checks (who uploaded what).

## Decisions

1. **A new status `loai_bo` instead of reusing `noi_bo`.**
   - `noi_bo` means "a good photo the client did not allow to be published". Its counts and its "Mở lại" belong to the lead architect.
   - Putting mistakes there would mix two meanings and force architects to wait for an approver.
   - Alternative considered: a boolean `da_loai_bo` column. Rejected because a photo would then carry two state fields and the flags could contradict each other. The single-status model is what makes the flow easy to reason about.

2. **Soft delete, not hard delete.**
   - A hard delete would also have to remove the 480/960/1600 copies and the original from disk, outside the transaction, and it would lose the audit trail.
   - A mistaken discard would be unrecoverable.
   - Disk cost: one photo, plus its three resized copies, per mistake. That is negligible.

3. **Two `BACK` entries and two STAFF endpoints, not a widened `reopen`.**
   - Entries: `"discard": ({"draft"}, "loai_bo", "loai_bo", "discard")` and `"restore": ({"loai_bo"}, "draft", "khoi_phuc", "restore")`.
   - Endpoints: `POST /spaces/discard` and `POST /spaces/restore` with `require(*STAFF)`, reusing `MoveBack` (so the 5–500 character reason rule comes for free).
   - Widening `reopen` to accept `loai_bo` would either let architects reopen `noi_bo` photos or need a role check that depends on the source status inside one endpoint. Two small endpoints keep each permission flat.

4. **Advance needs no change.** `loai_bo` is not a key of `NEXT`, so `_advance` already answers 409 ("final state"). The UI's `canAdvance` is keyed on `NEXT_STATUS`, so it hides the button too.

5. **Re-upload resets only `loai_bo`.**
   - The UPSERT gets `review_status = CASE WHEN space.review_status = 'loai_bo' THEN 'draft' ELSE space.review_status END` and clears `ly_do_duyet` in the same case.
   - Keeping today's rule for every other status preserves the existing behaviour. (The open weakness, that a re-upload of a published photo changes it without review, is a separate change.)
   - The ingest task already writes `review_log 'ingest'`, so the move back to draft can be traced.

6. **Notice: same path as a return.** `notify_returned` gets the two new kinds in `KIND_VI`. When the architect discards their own photo, the notice goes to themselves. This is accepted, because the notice is only a server log line without email, and it keeps the code path single.

7. **UI.**
   - `loai_bo: 'Đã loại bỏ'` is added to `STATUS_VI` in `src/api.js`. The tab strip is generated from `STATUS_VI`, so the tab appears without template work.
   - The "Loại bỏ" button sits next to the other backward buttons and goes through the existing `ask()` reason dialog, via the `CALL` and `ACTION_VI` maps.
   - "Khôi phục" works the same way on the new tab.
   - The bulk bar gets "Loại bỏ N mục" on "Nháp".

## Risks / Trade-offs

- **[A discarded photo can still be opened by its direct `/images/<path>` URL]** → This is the same for drafts today, and is already recorded as a known limit in unpublish-photos. No change here.
- **[Any staff member can discard another architect's draft]** → The reason is mandatory, the action is logged, the uploader is told, and it is undoable with "Khôi phục". Ownership rules are out of scope.
- **[Discarded photos accumulate]** → They are visible in their own tab. A purge job can come later if the count matters.

## Migration Plan

- No schema migration: `review_status` is free text.
- Deploy backend and frontend together, because an older frontend simply has no button.
- Rollback: reopen any `loai_bo` rows (`UPDATE space SET review_status='draft' WHERE review_status='loai_bo'`) before reverting the code. Otherwise they become unreachable in the UI.
