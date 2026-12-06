# Design

## Context

`space.materials` (`text[]`) is written in four places:
- `pipeline/store.save_records`: ingest (`POST /spaces/ingest` through the task queue), `ingest.py` and `sync_projects.py`;
- `relabel.py`, with its own `UPDATE`;
- `PATCH /spaces/{id}` (`api.py`), from the review card's "Vật liệu" field;
- `seed_taxonomy.py`, which rewrites the column unchanged only to fire the trigger.

The `sync_ai_tags` trigger (`schema.sql`) re-tags the "Vật liệu" dimension on every `UPDATE OF materials`. A name matches a value when it equals one of the value's synonyms or starts with it followed by a space. The synonyms are accented: "gỗ", "đá", "kính", "kim loại", "vải", "mây", "tre", "da", "gốm", "sứ", "gạch".

`space_knowledge.compose` puts "Vật liệu: …" into the assistant's photo knowledge of published photos. The `cap_nhat_chi_muc` task rewrites that knowledge for a list of photos; the taxonomy merge already uses it.

**What the data looks like** (counted on the current database): the library holds 224 distinct material names.
- 14 names contain underscores, spread over 5 photos.
- 4 names have no underscores but no accents either: "kim loai", "kinh", "vai", "son hieu ung".
- A prototype of the rule below fixes all 18 names and changes nothing else.

## Goals / Non-Goals

**Goals:**
- one normalizer for every write path;
- a repeatable pass over the existing library;
- tags and photo knowledge that follow the corrected names.

**Non-Goals:**
- merging synonyms ("đá cẩm thạch" and "đá marble" both stay);
- fixing the case of older names ("Gỗ tự nhiên");
- correcting a material the model got wrong (for example leather taken for stone), which is still the reviewer's job;
- changing the taxonomy or the trigger.

## Decisions

### Restore accents from the library itself, not from a dictionary or a model call
A name without accents is matched, with accents ignored (`taxonomy.fold`), against the accented names already stored on other photos. The most frequent match wins: "kinh" becomes "kính", "da cam thach" becomes "đá cẩm thạch".

- **Why:** the library already spells the same materials correctly hundreds of times, so this is free, deterministic, testable, and grows with the data.
- **Alternatives considered:**
  - A Gemma call per photo: it costs credit, gives a different answer each run, and needs the image.
  - A hand-written dictionary: it goes stale.

### Only accented names are candidates; vat_lieu synonyms are protected
The candidate set holds only names that contain at least one accent. A broken name such as "kinh" can therefore never become the target for others.

Some bare words without accents are real Vietnamese, the main one being "da" (leather). They are kept when they are a synonym or a value name of the "Vật liệu" dimension, read from the taxonomy at run time.

- **Alternative considered:** "keep any name that already occurs verbatim". The prototype showed why it fails: the broken photos themselves put "kinh" and "kim loai" into the library, so the rule kept them.

### One module, called at each write site
`pipeline/materials.py` has two parts:
- `normalize(names, conn)`: it reads the vocabulary, one `SELECT` over `unnest(materials)` and the vat_lieu synonyms, then applies the pure function `normalize_with(names, vocab, keep)`;
- `__main__`: the pass over the library.

It is called by:
- `store.save_records`, before the UPSERT, which covers ingest, folder sync and `ingest.py`;
- `relabel.py`;
- the PATCH handler.

The PATCH handler normalizes **before** it compares with the stored value. Saving "kinh" on a photo that already holds "kính" is then no change, and it is not refused at a closed stage.

The vocabulary is read on each call, not cached. Saves are one photo at a time, and one query of about 200 rows is negligible.

- **Alternative considered:** normalizing inside the trigger. That would fix tags only. The text shown on the card, on the public page and in the assistant would stay wrong.

### The prompt states the format
One line in the materials section of `SYSTEM_PROMPT`. The normalizer remains the safety net, because the model does not always follow instructions.

### The pass writes through the normal path and logs like a review edit
For each photo whose normalized list differs, the command:
1. runs `UPDATE space SET materials`, which fires the trigger and re-tags;
2. inserts a `review_log` row with action `edit` and detail `{"from": {"materials": old}, "to": {"materials": new}, "nguon": "chuan_hoa_vat_lieu"}`, and no user;
3. collects the published ids and queues one `cap_nhat_chi_muc` task for them.

All of this runs in one transaction. By default the command is a dry run.

Stage-scoped editing does not apply. This is a data repair that does not change the meaning of the field, in the same way the taxonomy merge is exempt, and the log keeps it reviewable.

## Risks / Trade-offs

- **[Risk] The most frequent accented form is the wrong one for an ambiguous word,** for example "da" becoming "đá" instead of leather.
  → "da" is protected as a vat_lieu synonym. Every other ambiguous case is listed by the dry run before anything is written, and the log records the old value.
- **[Risk] A legitimate unaccented brand or foreign word gets accented.**
  → It only changes if an accented name with exactly the same letters exists. "marble" and "inox" have none.
- **[Trade-off] Restored names take the library's lower-case form,** while untouched names keep their original case.
- **[Risk] The photo-knowledge rewrite calls the embedding API.**
  → It covers only the changed published photos (4 today), through the existing worker.

## Migration Plan

1. Deploy the code: prompt, normalizer and call sites.
2. Run the pass as a dry run (`docker compose exec backend python -m pipeline.materials`) and review the list.
3. Run it with `--apply`.
4. Check that no material contains `_`, and that photo 13736 is tagged with the five values.

**Rollback:** the review log holds every old list, so a single `UPDATE` per photo restores it.
