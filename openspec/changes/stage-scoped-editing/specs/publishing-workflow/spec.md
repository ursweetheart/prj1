## ADDED Requirements

### Requirement: Labels open only in Nháp and Chờ duyệt
For every role except admin, a photo's labels (room type, style), materials, hotspots and new-value suggestions SHALL be editable only in "Nháp" by architects and lead architects, and in "Chờ duyệt" by lead architects. In every other stage these roles SHALL NOT change them.

#### Scenario: Architect fixes a label in draft
- **WHEN** an architect changes the style of a draft and saves
- **THEN** the change is kept and logged

#### Scenario: Labels closed while editing text
- **WHEN** a lead architect changes the room type of a photo in "Chờ biên tập"
- **THEN** the server answers 409 and the room type is unchanged

#### Scenario: Lead architect fixes a label during review
- **WHEN** a lead architect changes the style of a photo in "Chờ duyệt"
- **THEN** the change is kept and logged

#### Scenario: Architect during review
- **WHEN** an architect changes the materials of a photo in "Chờ duyệt"
- **THEN** the server answers 403

#### Scenario: Published photo
- **WHEN** a lead architect changes the caption or the hotspots of a published photo
- **THEN** the server answers 409, the message says to take the photo down to edit it, and the photo is unchanged

### Requirement: Caption and alt text open from Nháp to Chờ duyệt
For every role except admin, a photo's caption and alt text SHALL be editable only in "Nháp" by architects and lead architects, in "Chờ biên tập" by content editors, architects and lead architects, and in "Chờ duyệt" by content editors and lead architects. In every other stage these roles SHALL NOT change them.

#### Scenario: Architect writes the first caption
- **WHEN** an architect changes the caption of a draft and saves
- **THEN** the change is kept and logged

#### Scenario: Architect and content editor polish together
- **WHEN** a photo is in "Chờ biên tập" and the architect, then a content editor, each change its caption
- **THEN** both changes are kept and logged

#### Scenario: Content editor in draft
- **WHEN** a content editor changes the caption of a draft
- **THEN** the server answers 403 (the caption is open in draft, but to architects) and the caption is unchanged

### Requirement: Admins may edit at every stage
An admin SHALL be able to change the labels, materials, hotspots, caption and alt text of a photo at every stage, published photos included, and suggest new values for it. Every such change SHALL be written to the review log as any other edit.

#### Scenario: Admin fixes a published caption
- **WHEN** an admin changes the caption of a published photo
- **THEN** the change is kept, shown on the site, and logged with the admin, the old and the new caption

### Requirement: A closed field is refused with the way forward
A change to a field that is closed at the photo's stage SHALL be refused with 409 naming the stage and the action that reopens it ("Trả về nháp", or "Gỡ khỏi website để sửa" for a published photo). A change to a field open at the stage but not to the caller's role SHALL be refused with 403. Only fields whose value actually changes SHALL be checked.

#### Scenario: Unchanged labels sent with a caption
- **WHEN** a content editor saves a photo in "Chờ biên tập" sending its unchanged labels together with a new caption
- **THEN** the caption is saved

### Requirement: Project tags stay open
Project and investment-level tags set by people SHALL stay editable by staff at every stage, for one photo or a whole project, and SHALL be logged as today.

#### Scenario: Tag a published project
- **WHEN** an architect sets "Loại công trình" for a project whose photos are all published
- **THEN** every photo of the project carries the tag

### Requirement: The review card shows only the stage's work
The review card SHALL NOT show fields that are closed to the viewer at the photo's stage, including the AI label line and the hotspot editor. It SHALL keep the photo, its path, the reason line and the stage's actions, and SHALL say in one line what the stage is for. For an admin it SHALL show every field at every stage.

#### Scenario: Card in "Chờ biên tập"
- **WHEN** a content editor or an architect opens a photo in "Chờ biên tập"
- **THEN** the card shows the caption and alt text fields, and no label, material or hotspot field

#### Scenario: Card of a published photo
- **WHEN** a lead architect opens the "Đã đăng" tab
- **THEN** each card shows the photo, its path, its publish date and "Gỡ khỏi website", and no editable field

#### Scenario: Admin card
- **WHEN** an admin opens any tab
- **THEN** each card shows every editable field

### Requirement: Re-upload replaces only a draft
An uploaded file whose path matches an existing photo SHALL be accepted only when that photo is in "Nháp" or "Đã loại bỏ", or when the uploader is an admin. Otherwise that file alone SHALL be refused before anything is written, with the photo's stage and what to do, and the other files of the upload SHALL be processed.

#### Scenario: Re-upload over a published photo
- **WHEN** an architect uploads a file with the same name as a published photo in the same project
- **THEN** that file is refused with "Đã đăng", the published photo and its image are unchanged, and the other files are queued

#### Scenario: Re-upload over a draft
- **WHEN** an architect uploads a file with the same name as a draft
- **THEN** it is queued and replaces the draft as today
