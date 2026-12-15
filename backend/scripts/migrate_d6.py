# -*- coding: utf-8 -*-
"""D6 迁移：专业目录维护（FR-M3-02）与专业热度。

给 major_catalog 增加 status/version/updated_at；幂等。
用法（backend 目录）：python scripts/migrate_d6.py
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import inspect, text  # noqa: E402

from app.core.database import engine  # noqa: E402
from app.models import entities  # noqa: F401,E402


def main():
    inspector = inspect(engine)
    if 'major_catalog' not in inspector.get_table_names():
        print('major_catalog 不存在，先执行 python -m app.seed')
        return
    columns = {col['name'] for col in inspector.get_columns('major_catalog')}
    statements = []
    if 'status' not in columns:
        statements.append("ALTER TABLE major_catalog ADD COLUMN status VARCHAR(20) DEFAULT 'published'")
    if 'version' not in columns:
        statements.append('ALTER TABLE major_catalog ADD COLUMN version INTEGER DEFAULT 1')
    if 'updated_at' not in columns:
        statements.append('ALTER TABLE major_catalog ADD COLUMN updated_at DATETIME')
    with engine.begin() as conn:
        for sql in statements:
            conn.execute(text(sql))
        conn.execute(text("UPDATE major_catalog SET status='published' WHERE status IS NULL"))
        conn.execute(text('UPDATE major_catalog SET version=1 WHERE version IS NULL'))
    print('D6 migrated: added', len(statements), 'columns; major_catalog status/version/updated_at ready')


if __name__ == '__main__':
    main()
