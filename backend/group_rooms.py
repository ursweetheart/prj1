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

PROMPT = """These {n} interior renders come from one design project, shown on contact sheets: each photo carries its tag
(#id) in its top-left corner.
Group them by PHYSICAL ROOM: two images belong together only if they show the same room (same walls, windows,
ceiling and fixed furniture) from another angle or crop. Same style or similar furniture is NOT enough.
Return JSON: [{{"ten": "<short Vietnamese room name, e.g. Phòng khách>", "ids": [<id>, ...],
"dai_dien": <id of the clearest photo without a project name written over it>}}]. Every id in exactly one room."""


def check(slug: str, rooms: list[dict], ids: set[int]):
    seen = [i for r in rooms for i in r["ids"]]
    assert sorted(seen) == sorted(ids), f"{slug}: photos not placed once: {set(seen) ^ ids}"
    assert all(r["dai_dien"] in r["ids"] for r in rooms), f"{slug}: a cover outside its room"


def sheets(rows, per: int = 9, tile: int = 400) -> list[str]:
    """Photos -> base64 JPEG contact sheets of `per` tiles, each tagged #id. shortcut: Gemma 4 on Vertex takes at most 4
    images a request, so a project of more than 4 * per photos does not fit; split the project when one does."""
    from PIL import ImageDraw, ImageFont
    cols = 3
    font = ImageFont.load_default(size=36)
    out = []
    for i in range(0, len(rows), per):
        chunk = rows[i:i + per]
        sheet = Image.new("RGB", (cols * tile, -(-len(chunk) // cols) * tile), "white")
        for j, (sid, path) in enumerate(chunk):
            im = Image.open(IMG_DIR / path).convert("RGB")
            im.thumbnail((tile - 8, tile - 8))
            x, y = (j % cols) * tile, (j // cols) * tile
            sheet.paste(im, (x + 4, y + 4))
            d = ImageDraw.Draw(sheet)
            d.rectangle((x + 4, y + 4, x + 120, y + 48), fill="black")
            d.text((x + 10, y + 6), f"#{sid}", fill="yellow", font=font)
        buf = io.BytesIO()
        sheet.save(buf, "JPEG", quality=85)
        out.append(base64.b64encode(buf.getvalue()).decode())
    return out


def ask(conn, slug: str) -> list[dict]:
    from pipeline import vertex
    rows = conn.execute("SELECT id, relative_path FROM space WHERE du_an_slug = %s ORDER BY id", (slug,)).fetchall()
    parts = [{"text": PROMPT.format(n=len(rows))}]
    parts += [{"inline_data": {"mime_type": "image/jpeg", "data": s}} for s in sheets(rows)]
    rooms, _ = vertex.generate(parts, temperature=0)
    rooms = tidy(rooms, [sid for sid, _ in rows])
    check(slug, rooms, {sid for sid, _ in rows})
    return rooms


def tidy(rooms, ids: list[int]) -> list[dict]:
    """A model's reply -> valid rooms: a lone room or a wrapped list unwrapped, unknown/repeated ids dropped, a photo it
    left out becomes its own room (never merged by guess), a cover outside its room replaced by the room's first photo."""
    if isinstance(rooms, dict):
        rooms = [rooms] if "ids" in rooms else next(iter(rooms.values()))
    seen, out = set(), []
    for r in rooms:
        keep = [i for i in dict.fromkeys(int(x) for x in r.get("ids", [])) if i in ids and i not in seen]
        if keep:
            seen.update(keep)
            cover = r.get("dai_dien")
            out.append({"ten": r.get("ten") or "Phòng", "ids": keep, "dai_dien": cover if cover in keep else keep[0]})
    out += [{"ten": "Phòng", "ids": [i], "dai_dien": i} for i in ids if i not in seen]
    return out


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
