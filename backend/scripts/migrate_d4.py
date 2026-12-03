# -*- coding: utf-8 -*-
"""D4 迁移：新建 announcements / admission_charters 表（内容发布）。

只处理本地 SQLite 演示库；幂等。
用法（backend 目录）：
    python scripts/migrate_d4.py
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.models import entities  # noqa: F401,E402
from app.models.entities import AdmissionCharter, Announcement  # noqa: E402


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        announcements = len(db.scalars(select(Announcement)).all())
        charters = len(db.scalars(select(AdmissionCharter)).all())
    print(f'D4 migrated: announcements={announcements}, charters={charters}')


if __name__ == '__main__':
    main()
