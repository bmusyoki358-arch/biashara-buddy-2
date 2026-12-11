#!/usr/bin/env python3
"""Online-safe SQLite backup using the SQLite backup API."""
import os, sqlite3
from pathlib import Path
from datetime import datetime, timezone
source=Path(os.environ.get('DATABASE_PATH','instance/biashara_buddy.db'))
target_dir=Path(os.environ.get('BACKUP_DIR','backups')); target_dir.mkdir(parents=True,exist_ok=True)
if not source.exists(): raise SystemExit(f'Database not found: {source}')
target=target_dir/f"biashara_buddy_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.sqlite3"
with sqlite3.connect(source) as src, sqlite3.connect(target) as dst:
    src.backup(dst)
    result=dst.execute('PRAGMA integrity_check').fetchone()[0]
    if result!='ok': raise SystemExit(f'Backup integrity check failed: {result}')
print(target)
