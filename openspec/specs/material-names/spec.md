# material-names Specification

## Purpose
A photo's material names are plain Vietnamese words with accents, never codes, so that people can read them, the "Vật liệu" filter finds the photo, and the assistant describes it correctly.

## Requirements

### Requirement: The classifier is asked for Vietnamese material names
The classification prompt SHALL state that `materials` are written in Vietnamese with accents, in lowercase, with words separated by spaces, and without codes or underscores.

#### Scenario: Prompt carries the format
- **WHEN** a photo is sent to the model
- **THEN** the prompt asks for materials such as "gỗ óc chó", not "go_oc_cho"

### Requirement: Material names are normalized when saved
Every write of a photo's materials SHALL store normalized names: ingest, folder sync, relabel and the review card's "Lưu".

#### Scenario: Saved from the review card
- **WHEN** a reviewer saves "kinh, kim_loai" on the review card
- **THEN** the photo stores "kính, kim loại"

### Requirement: How a material name is normalized
Normalization SHALL turn underscores into spaces and collapse repeated spaces. A name without accents SHALL become the accented name the library already uses most often for the same letters. A name with accents, a name with no accented match, and a bare synonym of the "Vật liệu" dimension (for example "da", leather) SHALL be kept, apart from the underscores.

#### Scenario: Codes from the model
- **WHEN** the model returns `["da", "da_marble", "kim_loai_ma", "vai_det", "kinh"]`
- **THEN** the photo stores `["da", "đá marble", "kim loại mạ", "vải dệt", "kính"]`

#### Scenario: Accented name with underscores
- **WHEN** the model returns "kim_loại_mạ_vàng"
- **THEN** the photo stores "kim loại mạ vàng"

#### Scenario: Leather stays leather
- **WHEN** a reviewer saves "da" on the review card
- **THEN** "da" is stored and the photo is tagged "Da" in "Vật liệu"

#### Scenario: Unknown word
- **WHEN** a name has no accents and no accented name in the library matches it, for example "inox"
- **THEN** it is stored as written

### Requirement: Material tags follow the stored names
After normalization, the "Vật liệu" tags of a photo SHALL be those its stored names match. A name such as "kính" or "kim loại mạ" SHALL give the tags "Kính" and "Kim loại".

#### Scenario: Tags restored
- **WHEN** photo 13736's materials are normalized
- **THEN** it is tagged "Da", "Đá", "Kim loại", "Vải" and "Kính", and the material filter lists it once it is published

### Requirement: The existing library is normalized once
A command SHALL apply the same normalization to every photo in the library, whatever its status. By default it SHALL only list the photos it would change, with before and after. With the apply option it SHALL:
- write each change and record it in the review log, with the old and new names and its source;
- rewrite the photo knowledge of each changed published photo;
- leave unchanged photos untouched.

Running it a second time SHALL change nothing.

#### Scenario: Dry run
- **WHEN** the command runs without the apply option
- **THEN** it prints each affected photo with its old and new materials, and the database is unchanged

#### Scenario: Apply
- **WHEN** the command runs with the apply option
- **THEN** no stored material contains an underscore, each changed photo has a review-log entry, and published ones have new photo knowledge

#### Scenario: Run twice
- **WHEN** the command is applied again
- **THEN** it reports no photos to change
