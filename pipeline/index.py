#!/usr/bin/env python3
"""Build SQLite FTS5 indexes: passages_fts, works_fts, editions_fts, topics_fts.

Standalone FTS tables whose rowid mirrors the base table rowid.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CATALOG, get_db, now_iso, save_json  # noqa: E402


def main() -> int:
    t0 = time.time()
    conn = get_db()
    stats = {}

    conn.execute("DELETE FROM passages_fts")
    conn.execute("INSERT INTO passages_fts(rowid, text, translation) SELECT rowid, text, translation FROM passages")
    conn.commit()
    stats["passages_fts"] = conn.execute("SELECT COUNT(*) c FROM passages_fts").fetchone()["c"]
    print(f"passages_fts: {stats['passages_fts']:,} rows ({time.time()-t0:.0f}s)", flush=True)

    conn.execute("DELETE FROM works_fts")
    conn.execute(
        "INSERT INTO works_fts(rowid, title_sa, title_translit, title_en, aliases, description) "
        "SELECT rowid, title_sa, title_translit, title_en, aliases, description FROM works"
    )
    conn.commit()
    stats["works_fts"] = conn.execute("SELECT COUNT(*) c FROM works_fts").fetchone()["c"]
    print(f"works_fts: {stats['works_fts']:,} rows ({time.time()-t0:.0f}s)", flush=True)

    conn.execute("DELETE FROM editions_fts")
    conn.execute(
        """INSERT INTO editions_fts(rowid, title, author, publisher)
           SELECT e.rowid, e.title, COALESCE(p.name, n.author_name), e.publisher
           FROM editions e
           LEFT JOIN persons p ON p.id = e.author_id
           LEFT JOIN norm_meta n ON n.edition_id = e.id"""
    )
    conn.commit()
    stats["editions_fts"] = conn.execute("SELECT COUNT(*) c FROM editions_fts").fetchone()["c"]
    print(f"editions_fts: {stats['editions_fts']:,} rows ({time.time()-t0:.0f}s)", flush=True)

    conn.execute("DELETE FROM topics_fts")
    conn.execute(
        "INSERT INTO topics_fts(rowid, name, aliases, description) "
        "SELECT rowid, name, aliases, description FROM topics"
    )
    conn.commit()
    stats["topics_fts"] = conn.execute("SELECT COUNT(*) c FROM topics_fts").fetchone()["c"]
    print(f"topics_fts: {stats['topics_fts']:,} rows ({time.time()-t0:.0f}s)", flush=True)

    for t in ("passages_fts", "works_fts", "editions_fts", "topics_fts"):
        conn.execute(f"INSERT INTO {t}({t}) VALUES('optimize')")
    conn.commit()
    conn.execute("ANALYZE")
    conn.commit()

    stats["at"] = now_iso()
    stats["seconds"] = round(time.time() - t0, 1)
    save_json(CATALOG / "index_stats.json", stats)
    print("index:", json.dumps(stats))
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
