#!/usr/bin/env python3
"""Create a consistent SQLite backup and a migration inventory before PostgreSQL cutover."""
import argparse, json, sqlite3
from pathlib import Path
from datetime import datetime, timezone

p=argparse.ArgumentParser()
p.add_argument('--database', required=True)
p.add_argument('--output-dir', default='migration_artifacts')
a=p.parse_args()
src=Path(a.database).resolve(); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
if not src.exists(): raise SystemExit(f'Database not found: {src}')
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
backup=out/f'biashara_buddy_{stamp}.sqlite3'
with sqlite3.connect(src) as source, sqlite3.connect(backup) as target:
    source.backup(target)
    integrity=target.execute('PRAGMA integrity_check').fetchone()[0]
    if integrity != 'ok': raise SystemExit(f'SQLite integrity check failed: {integrity}')
    tables=[r[0] for r in target.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    counts={name: target.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0] for name in tables}
    inventory={'created_at':datetime.now(timezone.utc).isoformat(),'source':str(src),'backup':str(backup),'integrity_check':integrity,'tables':counts,'total_rows':sum(counts.values()),'cutover_note':'This is a backup and inventory only. It does not switch the Flask application to PostgreSQL.'}
(out/'inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
print(json.dumps(inventory,indent=2))
