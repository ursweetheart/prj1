"""Material names are Vietnamese words, never codes (change normalize-material-names).

The model sometimes writes `space.materials` as codes ("da_marble", "kim_loai_ma", "kinh"): the card and the Space page
show them, and the sync_ai_tags trigger, which matches accented synonyms, loses the photo's "Vật liệu" tags. Every write
of materials goes through normalize(): '_' -> ' ', and a name without accents takes the accented name the library uses
most often for the same letters ("kinh" -> "kính"). The vat_lieu synonyms and value names ("da", leather) are kept.

    python -m pipeline.materials            # list the photos whose materials would change
    python -m pipeline.materials --apply    # change them, log each in review_log, refresh published photo knowledge
"""
import sys
from collections import Counter, defaultdict

from psycopg.rows import tuple_row
from psycopg.types.json import Jsonb

from pipeline.taxonomy import fold


def _clean(name: str) -> str:
    return " ".join(name.replace("_", " ").split())


def vocabulary(conn) -> tuple[dict, set]:
    """(folded letters -> Counter of accented names in use, names never to change)."""
    cur = conn.cursor(row_factory=tuple_row)
    by = defaultdict(Counter)
    for name, n in cur.execute("SELECT m, count(*) FROM space, unnest(materials) m GROUP BY m").fetchall():
        t = _clean(name).lower()
        if t and fold(t) != t:  # only accented names are candidates: a broken "kinh" never becomes the target
            by[fold(t)][t] += n
    keep = set()
    for ten, syn in cur.execute("SELECT g.ten, g.tu_dong_nghia FROM gia_tri_phan_loai g JOIN chieu_phan_loai c "
                                "ON c.id = g.chieu_id WHERE c.ma_dinh_danh = 'vat_lieu'").fetchall():
        keep |= {ten.lower(), *(s.lower() for s in syn or [])}
    return by, keep


def normalize_with(names, by: dict, keep: set) -> list[str]:
    out = []
    for name in names or []:
        t = _clean(name)
        if not t:
            continue
        low = t.lower()
        if fold(low) == low and low not in keep and by.get(low):
            t = by[low].most_common(1)[0][0]
        out.append(t)
    return out


def normalize(names, conn) -> list[str] | None:
    if names is None:
        return None
    return normalize_with(names, *vocabulary(conn))


def run(conn, apply: bool = False, ids: list[int] | None = None) -> list[tuple]:
    """[(id, path, status, old, new)] of the photos whose materials change; written and logged only when apply.
    ids limits the pass to those photos (tests)."""
    cur = conn.cursor(row_factory=tuple_row)
    by, keep = vocabulary(conn)
    changed = []
    for sid, path, status, old in cur.execute("SELECT id, relative_path, review_status, materials FROM space "
                                              "WHERE materials IS NOT NULL AND (%s::int[] IS NULL OR id = ANY(%s)) ORDER BY id",
                                              (ids, ids)).fetchall():
        new = normalize_with(old, by, keep)
        if new != list(old):
            changed.append((sid, path, status, list(old), new))
    if apply and changed:
        for sid, _, _, old, new in changed:
            cur.execute("UPDATE space SET materials = %s WHERE id = %s", (new, sid))  # sync_ai_tags re-tags vat_lieu
            cur.execute("INSERT INTO review_log (space_id, user_id, action, detail) VALUES (%s, NULL, 'edit', %s)",
                        (sid, Jsonb({"from": {"materials": old}, "to": {"materials": new}, "nguon": "chuan_hoa_vat_lieu"})))
        published = [c[0] for c in changed if c[2] == "published"]
        if published:  # their photo knowledge says "Vật liệu: ..."
            from pipeline import intake, space_knowledge  # noqa: F401  (space_knowledge registers the handler)
            intake.enqueue(conn, "cap_nhat_chi_muc", {"space_ids": published}, None)
    return changed


if __name__ == "__main__":
    import psycopg

    from pipeline.store import DSN

    apply = "--apply" in sys.argv[1:]
    with psycopg.connect(DSN) as conn:
        rows = run(conn, apply)
    for sid, path, status, old, new in rows:
        print(f"{sid:>6} {status:<10} {path}\n       {', '.join(old)}\n    -> {', '.join(new)}")
    print(f"{len(rows)} ảnh {'đã đổi' if apply else 'sẽ đổi (chạy lại với --apply để ghi)'}")
