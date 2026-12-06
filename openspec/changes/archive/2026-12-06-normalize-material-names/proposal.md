# Proposal

## Why

Gemma sometimes writes a photo's materials as codes instead of Vietnamese words: `da_marble`, `kim_loai_ma`, `vai_det`, `kinh`. Five photos have underscored codes (13736 `saigon-4`, still in "Nháp"; 32, 39, 72 and 94, already published). A few more have unaccented words without underscores ("kim loai", "kinh", "vai", "son hieu ung").

The cause is the classification prompt. It asks for a **code** for room type and style, but says nothing about the format of `materials`, so the model sometimes copies the code style.

This affects more than the display:
- the review card and the public Space page show the codes;
- the trigger that tags the "Vật liệu" dimension matches accented synonyms ("kính", "kim loại", "đá"), so these photos lose their material tags (13736 keeps only "Da"; 72 has none);
- the visitor's material filter does not find them;
- the assistant's photo knowledge carries the codes.

## What Changes

- **The prompt states the format.** `materials` is written in Vietnamese with accents, in lowercase, with words separated by spaces, for example "gỗ óc chó". No codes, no underscores.
- **Materials are normalized whenever they are saved:** at ingest (upload and folder sync), on relabel, and on the review card's "Lưu".
  - Underscores become spaces.
  - A word without accents takes the accented form the library already uses most often for the same letters. For example "kinh" becomes "kính", and "da_marble" becomes "đá marble".
  - The bare synonyms of the "Vật liệu" dimension (for example "da", meaning leather) are kept as typed.
  - A word with accents, or one with no accented match, only loses its underscores.
- **One normalization pass over every photo in the current library, in any status.**
  - Every photo whose materials change is written to the review log.
  - The tagging trigger then re-tags the "Vật liệu" dimension.
  - Published photos get their photo knowledge rewritten.
  - The pass runs as a command with a dry-run mode that lists what would change.
- **After the pass,** the review card and the public Space page show accented names, and the material filter finds these photos.

## Capabilities

### New Capabilities
- `material-names`: the form of a photo's material names (Vietnamese words, not codes), normalization on every save, and the one-off pass over existing photos.

### Modified Capabilities
None. Upload, review and publishing keep their requirements; only the material text they store is cleaned.

## Impact

- **Backend:**
  - `backend/pipeline/materials.py` (new): the normalizer, plus a `python -m pipeline.materials [--apply]` pass;
  - `backend/pipeline/multimodal_classifier.py`: the prompt line;
  - `backend/pipeline/store.py`, `backend/relabel.py` and the `PATCH /spaces/{id}` handler in `backend/api.py` call the normalizer before writing.
- **Data:** `space.materials` is rewritten for the affected photos. `space_gia_tri` is re-tagged through the existing `sync_ai_tags` trigger. `space_text` is rewritten for published photos.
- **No frontend change:** the review card and the Space page display what is stored.
- **Tests:** a new `backend/tests/test_materials.py`.
