# -*- coding: utf-8 -*-
"""D3 迁移：成绩导入批次/明细、加分专项审核，profiles 增加审核状态。

只处理本地 SQLite 演示库；幂等。
用法（backend 目录）：
    python scripts/migrate_d3.py
"""
import sqlite3
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, engine  # noqa: E402
from app.models import entities  # noqa: F401,E402

COLUMNS = (
    ('bonus_review_status', "VARCHAR(20) NOT NULL DEFAULT 'none'"),
    ('special_review_status', "VARCHAR(20) NOT NULL DEFAULT 'none'"),
)


def sqlite_path() -> Path:
    url = get_settings().database_url
    if not url.startswith('sqlite:///'):
        raise SystemExit('本脚本只处理本地 SQLite 演示库')
    path = Path(url[len('sqlite:///'):])
    return path if path.is_absolute() else (BACKEND_DIR / path).resolve()


def main() -> None:
    Base.metadata.create_all(engine)
    connection = sqlite3.connect(sqlite_path())
    try:
        existing = {row[1] for row in connection.execute('PRAGMA table_info(profiles)')}
        added = []
        for name, ddl in COLUMNS:
            if name not in existing:
                connection.execute(f'ALTER TABLE profiles ADD COLUMN {name} {ddl}')
                added.append(name)
        connection.execute("UPDATE profiles SET bonus_review_status='pending' "
                           "WHERE COALESCE(bonus_points, 0) > 0 AND (bonus_review_status IS NULL OR bonus_review_status='none')")
        connection.execute("UPDATE profiles SET special_review_status='pending' "
                           "WHERE special_programs IS NOT NULL AND special_programs NOT IN ('[]', 'null') "
                           "AND (special_review_status IS NULL OR special_review_status='none')")
        for table, column in (
                ('score_import_batches', 'user_id'), ('score_import_rows', 'batch_id'),
                ('profile_reviews', 'user_id'), ('profile_reviews', 'status')):
            connection.execute(f'CREATE INDEX IF NOT EXISTS ix_{table}_{column} ON {table}({column})')
        connection.commit()
        print(f'D3 migrated: profiles columns added={added or "none"}, '
              f'batches={connection.execute("SELECT count(*) FROM score_import_batches").fetchone()[0]}, '
              f'reviews={connection.execute("SELECT count(*) FROM profile_reviews").fetchone()[0]}')
    finally:
        connection.close()


if __name__ == '__main__':
    main()
