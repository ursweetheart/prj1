"""Group a project's photos by physical room, so several angles of one room are one space on the site.

    python group_rooms.py [--dry-run]     # apply rooms.json: space.phong = '<slug>/<n>', space.dai_dien = the cover
    python group_rooms.py --ask <slug>    # ask Gemini for a project's rooms, printed in rooms.json's format

rooms.json is checked by eye (grouped from contact sheets): every photo of a listed project sits in exactly one room.
Visitors see one photo per room (the published cover, else its lowest id); see pipeline/search.py ROOM_COVER.
"""

import base64
import io
import json
import sys
from pathlib import Path

import psycopg
from PIL import Image

from pipeline.store import DSN

IMG_DIR = Path("image_d3")
ROOMS = Path(__file__).with_name("rooms.json")

PROMPT = """These {n} interior renders come from one design project. Each image is preceded by its tag (#id).
Group them by PHYSICAL ROOM: two images belong together only if they show the same room (same walls, windows,
ceiling and fixed furniture) from another angle or crop. Same style or similar furniture is NOT enough.
Return JSON: [{{"ten": "<short Vietnamese room name, e.g. Phòng khách>", "ids": [<id>, ...],
"dai_dien": <id of the clearest photo without a project name written over it>}}]. Every id in exactly one room."""


def check(slug: str, rooms: list[dict], ids: set[int]):
    seen = [i for r in rooms for i in r["ids"]]
    assert sorted(seen) == sorted(ids), f"{slug}: photos not placed once: {set(seen) ^ ids}"
    assert all(r["dai_dien"] in r["ids"] for r in rooms), f"{slug}: a cover outside its room"


def ask(conn, slug: str) -> list[dict]:
    from pipeline import vertex
    rows = conn.execute("SELECT id, relative_path FROM space WHERE du_an_slug = %s ORDER BY id", (slug,)).fetchall()
    parts = [{"text": PROMPT.format(n=len(rows))}]
    for sid, path in rows:
        im = Image.open(IMG_DIR / path).convert("RGB")
        im.thumbnail((512, 512))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=80)
        parts += [{"text": f"#{sid}"}, {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}}]
    rooms, _ = vertex.generate(parts, temperature=0)
    check(slug, rooms, {sid for sid, _ in rows})
    return rooms


def main():
    with psycopg.connect(DSN) as conn:
        if "--ask" in sys.argv:
            slugs = sys.argv[sys.argv.index("--ask") + 1:]
            print(json.dumps({s: ask(conn, s) for s in slugs}, ensure_ascii=False, indent=2))
            return
        plan = json.loads(ROOMS.read_text())
        for slug, rooms in plan.items():
            ids = {i for (i,) in conn.execute("SELECT id FROM space WHERE du_an_slug = %s", (slug,))}
            check(slug, rooms, ids)  # a photo added or moved since rooms.json was written stops the run
            print(f"{slug}: {len(ids)} photos -> {len(rooms)} rooms")
            for n, r in enumerate(rooms, 1):
                conn.execute("UPDATE space SET phong = %s, dai_dien = (id = %s) WHERE id = ANY(%s)",
                             (f"{slug}/{n}", r["dai_dien"], r["ids"]))
        if "--dry-run" in sys.argv:
            conn.rollback()
        else:
            conn.commit()


if __name__ == "__main__":
    main()
