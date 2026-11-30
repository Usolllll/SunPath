# -*- coding: utf-8 -*-
"""RBAC 迁移：建 roles/user_roles 表，补角色字典，回填老用户角色。

幂等，可重复执行；只新增表/行，不改旧表结构。
用法（backend 目录）：
    python scripts/migrate_rbac.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.roles import ROLE_ADMIN, ROLE_CANDIDATE, ROLE_DEFS
from app.models.entities import Role, User, UserRole


def main() -> None:
    Base.metadata.create_all(engine)
    settings = get_settings()
    admin_emails = set(settings.admin_emails)
    with SessionLocal() as db:
        known = {role.code for role in db.scalars(select(Role)).all()}
        for code, name, description in ROLE_DEFS:
            if code not in known:
                db.add(Role(code=code, name=name, description=description))
        db.flush()

        added = {'candidate': 0, 'admin': 0}
        for user in db.scalars(select(User)).all():
            codes = {link.role_code for link in user.role_links}
            if ROLE_CANDIDATE not in codes:
                user.role_links.append(UserRole(role_code=ROLE_CANDIDATE))
                added['candidate'] += 1
            if (user.email or '').lower() in admin_emails and ROLE_ADMIN not in codes:
                user.role_links.append(UserRole(role_code=ROLE_ADMIN))
                added['admin'] += 1
        db.commit()
        role_count = len(db.scalars(select(Role)).all())
        user_count = len(db.scalars(select(User)).all())
        print(f'RBAC migrated: roles={role_count}, users={user_count}, '
              f'added candidate={added["candidate"]}, admin={added["admin"]}')


if __name__ == '__main__':
    main()
