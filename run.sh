#!/usr/bin/env bash
# Granthakosha pipeline runner (Git Bash / WSL / Linux / macOS).
# Usage: ./run.sh <target>   targets: harvest normalize dedupe validate text layers index export build all status
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONUTF8=1
PY="${PYTHON:-python}"

target="${1:-all}"
shift || true

case "$target" in
  harvest)
    "$PY" pipeline/harvest_ia.py "$@"
    ;;
  normalize)
    "$PY" pipeline/normalize.py "$@"
    ;;
  dedupe)
    "$PY" pipeline/dedupe.py "$@"
    ;;
  validate)
    "$PY" pipeline/validate.py "$@"
    ;;
  text)
    "$PY" pipeline/fetch_text.py "$@"
    ;;
  layers)
    "$PY" pipeline/ingest_layers.py "$@"
    ;;
  index)
    "$PY" pipeline/index.py "$@"
    ;;
  export)
    "$PY" pipeline/export.py "$@"
    ;;
  build)
    "$PY" pipeline/normalize.py "$@"
    "$PY" pipeline/dedupe.py
    "$PY" pipeline/ingest_layers.py
    "$PY" pipeline/validate.py
    ;;
  all)
    "$PY" pipeline/harvest_ia.py
    "$PY" pipeline/normalize.py
    "$PY" pipeline/dedupe.py
    "$PY" pipeline/ingest_layers.py
    "$PY" pipeline/fetch_text.py
    "$PY" pipeline/validate.py
    "$PY" pipeline/index.py
    "$PY" pipeline/export.py
    ;;
  status)
    "$PY" - <<'EOF'
import json, sqlite3
from pathlib import Path
root = Path(__file__).resolve().parent if "__file__" in globals() else Path(".")
db = root / "catalog" / "granthakosha.db"
if db.exists():
    c = sqlite3.connect(db)
    for t in ["works","editions","persons","lineage_edges","versions","passages","topics","topic_edges","topic_mentions","sources","harvest_log"]:
        try:
            print(f"{t:16s} {c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>12,}")
        except Exception as e:
            print(t, e)
    for t in ["passages_fts","works_fts","editions_fts","topics_fts"]:
        try:
            print(f"{t:16s} {c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>12,}")
        except Exception as e:
            print(t, e)
exp = root / "catalog" / "export" / "stats.json"
if exp.exists():
    s = json.loads(exp.read_text(encoding="utf-8"))
    print("export scope:", json.dumps(s.get("export_scope", {})))
EOF
    du -sh . 2>/dev/null || true
    ;;
  *)
    echo "unknown target: $target (use harvest|normalize|dedupe|validate|text|layers|index|export|build|all|status)" >&2
    exit 1
    ;;
esac
