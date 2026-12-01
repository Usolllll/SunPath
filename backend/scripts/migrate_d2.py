# -*- coding: utf-8 -*-
"""D2 迁移：universities 增加归属/状态/审核字段，新建 university_applications。

只处理本地 SQLite 演示库；幂等，可重复执行。
用法（backend 目录）：
    python scripts/migrate_d2.py
"""
import sqlite3
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, engine  # noqa: E402
from app.models import entities  # noqa: F401,E402  注册 ORM 模型，create_all 才会建新表

COLUMNS = (
    ('owner_user_id', 'INTEGER DEFAULT NULL'),
    ('status', "VARCHAR(20) NOT NULL DEFAULT 'published'"),
    ('reviewed_by', 'INTEGER DEFAULT NULL'),
    ('reviewed_at', 'DATETIME DEFAULT NULL'),
)


def sqlite_path() -> Path:
    url = get_settings().database_url
    if not url.startswith('sqlite:///'):
        raise SystemExit('本脚本只处理本地 SQLite 演示库')
    path = Path(url[len('sqlite:///'):])
    return path if path.is_absolute() else (BACKEND_DIR / path).resolve()


def main() -> None:
    Base.metadata.create_all(engine)
    db_path = sqlite_path()
    connection = sqlite3.connect(db_path)
    try:
        existing = {row[1] for row in connection.execute('PRAGMA table_info(universities)')}
        added = []
        for name, ddl in COLUMNS:
            if name not in existing:
                connection.execute(f'ALTER TABLE universities ADD COLUMN {name} {ddl}')
                added.append(name)
        connection.execute("UPDATE universities SET status='published' WHERE status IS NULL OR status=''")
        connection.execute('CREATE INDEX IF NOT EXISTS ix_universities_status ON universities(status)')
        connection.execute('CREATE INDEX IF NOT EXISTS ix_universities_owner ON universities(owner_user_id)')
        connection.execute('CREATE INDEX IF NOT EXISTS ix_uni_apps_status ON university_applications(status)')
        connection.execute('CREATE INDEX IF NOT EXISTS ix_uni_apps_user ON university_applications(user_id)')
        connection.commit()
        count = connection.execute('SELECT count(*) FROM universities').fetchone()[0]
        apps = connection.execute('SELECT count(*) FROM university_applications').fetchone()[0]
        print(f'D2 migrated: universities={count}, applications={apps}, added columns={added or "none"}')
    finally:
        connection.close()


if __name__ == '__main__':
    main()
