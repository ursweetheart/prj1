"""Share the project's content database with the team: projects, photos (labels, captions, rooms, hotspots, review
status), taxonomy and assistant knowledge. Nothing personal leaves the machine: accounts, leads, conversations and
visitor events are not exported, and staff e-mails / user ids are removed from the exported rows.

    python content_snapshot.py --export      # write seed/*.csv.gz from this database (then commit them)
    python content_snapshot.py               # show what an import would replace
    python content_snapshot.py --yes         # replace this database's content with seed/, copy the photos it needs

Import applies schema.sql first, so a database behind the code is brought up to date too. It REPLACES the content
tables; rows that point at them go with them (review history, visitor events, saved-photo lists, unanswered questions).
Photos: the website's project photos are copied from src/assets/projects into image_d3; any other photo is reported.
"""

import gzip
import shutil
import sys
from pathlib import Path

import psycopg

from pipeline.store import DSN

HERE = Path(__file__).parent
SEED = HERE / "seed"
IMG_DIR = HERE / "image_d3"
ASSETS = next((p for p in (HERE.parent / "src/assets/projects", Path("/src/assets/projects")) if p.is_dir()), None)
TABLES = ["du_an", "chieu_phan_loai", "gia_tri_phan_loai", "space", "space_text", "space_gia_tri", "kb_chunk"]  # parents first
REDACT = {"space": {"ly_do_duyet": "ly_do_duyet - 'boi'"},  # 'boi' = the reviewer's e-mail
          "kb_chunk": {"updated_by": "NULL"}}


def columns(c, table):
    return [r[0] for r in c.execute("SELECT column_name FROM information_schema.columns WHERE table_schema = 'public' "
                                    "AND table_name = %s ORDER BY ordinal_position", (table,))]


def export(c):
    SEED.mkdir(exist_ok=True)
    for t in TABLES:
        cols = columns(c, t)
        sel = ", ".join(f"{REDACT.get(t, {}).get(col, col)} AS {col}" for col in cols)
        with gzip.GzipFile(SEED / f"{t}.csv.gz", "wb", mtime=0) as f, \
                c.cursor().copy(f"COPY (SELECT {sel} FROM {t} ORDER BY 1, 2) TO STDOUT (FORMAT csv, HEADER)") as cp:
            for chunk in cp:
                f.write(chunk)
        print(f"{t}: {c.execute(f'SELECT count(*) FROM {t}').fetchone()[0]} rows")


def load(c):
    c.execute((HERE / "schema.sql").read_text(encoding="utf-8"))  # new tables/columns before the rows that use them
    c.execute(f"TRUNCATE {', '.join(TABLES)} CASCADE")
    for t in TABLES:
        with gzip.open(SEED / f"{t}.csv.gz", "rb") as f:
            header = f.readline().decode().strip()
            c.execute(f"DELETE FROM {t}")  # rows the space_ai_tags trigger made while space was loaded; the file has them
            with c.cursor().copy(f"COPY {t} ({header}) FROM STDIN (FORMAT csv)") as cp:
                while chunk := f.read(1 << 20):
                    cp.write(chunk)
        if "id" in header.split(","):
            c.execute(f"SELECT setval(pg_get_serial_sequence('{t}', 'id'), (SELECT max(id) FROM {t}))")
        print(f"{t}: {c.execute(f'SELECT count(*) FROM {t}').fetchone()[0]} rows")
    c.execute((HERE / "schema.sql").read_text(encoding="utf-8"))  # its backfills (e.g. nhan_bi_sua) see the new rows


def copy_photos(c):
    copied, missing = 0, []
    for rel, slug, name in c.execute("SELECT relative_path, du_an_slug, anh_trang FROM space ORDER BY id"):
        dst = IMG_DIR / rel
        if dst.exists():
            continue
        src = ASSETS / slug / name if ASSETS and slug and name else None
        if src and src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
        else:
            missing.append(rel)
    print(f"photos: {copied} copied from src/assets/projects, {len(missing)} not found (ask the team for image_d3):")
    for rel in missing:
        print("  ", rel)


def main():
    with psycopg.connect(DSN) as c:
        if "--export" in sys.argv:
            return export(c)
        if "--yes" not in sys.argv:
            def rows(t):  # an empty database has no tables yet
                return c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] if c.execute(
                    "SELECT to_regclass(%s)", (t,)).fetchone()[0] else 0
            print("Would replace:", ", ".join(f"{t} ({rows(t)})" for t in TABLES))
            print("and the rows pointing at them. Run again with --yes to do it.")
            return
        load(c)
    with psycopg.connect(DSN) as c:
        copy_photos(c)


if __name__ == "__main__":
    main()
