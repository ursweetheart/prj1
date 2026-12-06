"""content_snapshot --export: every content table is written and no staff e-mail or user id leaves the machine."""
import csv
import gzip
import re

import psycopg

import content_snapshot as snap
from pipeline.store import DSN


def test_export_writes_every_table_without_personal_data(tmp_path, monkeypatch):
    monkeypatch.setattr(snap, "SEED", tmp_path)
    with psycopg.connect(DSN) as c:
        snap.export(c)
        for t in snap.TABLES:
            text = gzip.open(tmp_path / f"{t}.csv.gz", "rt").read()
            assert text.splitlines()[0].split(",") == snap.columns(c, t)
            assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text), t
    with gzip.open(tmp_path / "kb_chunk.csv.gz", "rt", newline="") as f:
        assert all(r["updated_by"] == "" for r in csv.DictReader(f))
