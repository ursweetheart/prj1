## ADDED Requirements

### Requirement: Discard a draft uploaded by mistake
An architect, lead architect or admin SHALL be able to discard draft photos, for one photo or a selection, all or nothing, with a reason of 5 to 500 characters. A discarded photo SHALL move to "Đã loại bỏ". Its record, image files and log SHALL be kept. Only drafts (and, per the next requirement, photos in "Lưu nội bộ") SHALL be discarded: a selection containing any other status SHALL be refused with that photo named. Content editors SHALL get 403, and anonymous requests 401.

#### Scenario: Architect discards a wrong upload
- **WHEN** an architect discards a draft with the reason "Ảnh mặt tiền, tải nhầm"
- **THEN** the photo is in "Đã loại bỏ" and no longer in "Nháp"

#### Scenario: Mixed selection
- **WHEN** a discard names two drafts and one photo in "Chờ biên tập"
- **THEN** none of them moves and the error names the photo in "Chờ biên tập"

#### Scenario: Reason too short
- **WHEN** a discard is sent with the reason "sai"
- **THEN** the server answers 422 and the photo stays in "Nháp"

#### Scenario: Content editor tries
- **WHEN** a content editor sends a discard
- **THEN** the server answers 403

### Requirement: Discard an internal photo no longer kept
Lead architects and admins SHALL be able to discard photos in "Lưu nội bộ" that the studio no longer keeps, with the same reason, log and restore as a draft. An architect or content editor discarding a photo in "Lưu nội bộ" SHALL get 403, and nothing in that selection SHALL move.

#### Scenario: Lead architect clears an internal photo
- **WHEN** a lead architect discards a photo in "Lưu nội bộ" with a reason
- **THEN** the photo is in "Đã loại bỏ", the review log records it from noi_bo, and it can be restored to "Nháp"

#### Scenario: Architect tries an internal photo
- **WHEN** an architect discards a selection holding a draft and a photo in "Lưu nội bộ"
- **THEN** the server answers 403 and neither photo moves

### Requirement: Restore a discarded photo
An architect, lead architect or admin SHALL be able to restore discarded photos to "Nháp", for one photo or a selection, all or nothing, with a reason of 5 to 500 characters. Only discarded photos SHALL be restored. A discarded photo SHALL NOT be advanced.

#### Scenario: Restore after a wrong discard
- **WHEN** an architect restores a discarded photo with the reason "Loại nhầm, ảnh đúng dự án"
- **THEN** the photo is back in "Nháp" with its labels unchanged

#### Scenario: Advance a discarded photo
- **WHEN** an advance names a discarded photo
- **THEN** the server refuses it and the photo stays in "Đã loại bỏ"

### Requirement: A discard is logged, shown and told
A discard or restore SHALL be written to the review log with the user, time, status before and after, and the reason. The reason, who gave it and when SHALL be shown on the photo's card until it moves on. The architect who uploaded each photo SHALL be told as for a return. A failed notice SHALL NOT undo the change.

#### Scenario: Reason on the card
- **WHEN** a reviewer opens the "Đã loại bỏ" tab
- **THEN** each card shows "Đã loại bỏ: <reason>" with who discarded it and when

#### Scenario: Log entry
- **WHEN** a draft is discarded
- **THEN** the review log has an entry with action discard, from draft, to loai_bo and the reason

### Requirement: A discarded photo is never public
A discarded photo SHALL NOT appear on any public page, in search, in the style quiz, in the assistant's answers or in suggestions, and SHALL be listed only to staff.

#### Scenario: Visitor asks for discarded photos
- **WHEN** an anonymous request lists spaces with the status loai_bo
- **THEN** the result is empty

### Requirement: Re-uploading a discarded photo brings it back
When a photo with the same path as a discarded photo is uploaded again, the photo SHALL return to "Nháp" with the new analysis. Re-uploading a photo in any other status SHALL keep its status as today.

#### Scenario: Upload again after a discard
- **WHEN** an architect uploads a file whose path matches a discarded photo
- **THEN** the photo is in "Nháp" with the labels from the new upload
