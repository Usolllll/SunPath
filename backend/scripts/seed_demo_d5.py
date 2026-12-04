# -*- coding: utf-8 -*-
"""D5 演示数据：院校管理员、待审核申请、待审加分、公告/章程样例。

幂等，可重复执行；只影响本地 SQLite 演示库。
用法（backend 目录）：
    python scripts/seed_demo_d5.py
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.core.roles import ROLE_ADMIN, ROLE_CANDIDATE, ROLE_UNIVERSITY  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.entities import (  # noqa: E402
    AdmissionCharter, Announcement, Profile, ProfileReview, University,
    UniversityApplication, User, UserRole,
)

CAMPUS_EMAIL = 'campus@sunpath.cn'
CAMPUS_PASSWORD = 'Campus2026!'
PENDING_EMAIL = 'pending@sunpath.cn'
PENDING_PASSWORD = 'Pending2026!'


def utcnow():
    return datetime.now(timezone.utc)


def ensure_role(db, user, code, university_id=None):
    link = db.get(UserRole, (user.id, code))
    if link:
        if university_id is not None:
            link.university_id = university_id
        return link
    link = UserRole(user_id=user.id, role_code=code, university_id=university_id)
    db.add(link)
    return link


def main() -> None:
    with SessionLocal() as db:
        university = db.scalar(select(University).where(University.name == '浙江大学'))
        if not university:
            raise SystemExit('请先执行 python -m app.seed 初始化院校数据')
        admin = db.scalar(select(User).where(User.email == 'demo@sunpath.cn'))
        if not admin:
            raise SystemExit('缺少 demo 账号，请先执行 python -m app.seed')

        campus = db.scalar(select(User).where(User.email == CAMPUS_EMAIL))
        if not campus:
            campus = User(email=CAMPUS_EMAIL, name='浙大招生办',
                          password_hash=hash_password(CAMPUS_PASSWORD))
            db.add(campus)
            db.flush()
        ensure_role(db, campus, ROLE_CANDIDATE)
        ensure_role(db, campus, ROLE_UNIVERSITY, university.id)
        university.owner_user_id = campus.id
        if university.status != 'published':
            university.status = 'published'

        pending = db.scalar(select(User).where(User.email == PENDING_EMAIL))
        if not pending:
            pending = User(email=PENDING_EMAIL, name='待审核考生',
                           password_hash=hash_password(PENDING_PASSWORD))
            pending.profile = Profile(province='浙江', exam_year=2026, score=615, rank=26800,
                                      subjects=['物理', '化学', '生物'],
                                      regions=['浙江', '上海'], majors=['计算机', '电子信息'])
            db.add(pending)
            db.flush()
        ensure_role(db, pending, ROLE_CANDIDATE)

        existing_application = db.scalar(select(UniversityApplication).where(
            UniversityApplication.user_id == pending.id,
            UniversityApplication.status == 'pending'))
        if not existing_application:
            fudan = db.scalar(select(University).where(University.name == '复旦大学'))
            db.add(UniversityApplication(
                user_id=pending.id, university_id=(fudan or university).id,
                university_name=(fudan or university).name,
                license_no='DEMO-ZJ-2026-001', contact_name='招生办演示',
                contact_phone='0571-88880000', status='pending',
                remark='演示数据：等待运营审核'))

        existing_review = db.scalar(select(ProfileReview).where(
            ProfileReview.user_id == pending.id, ProfileReview.status == 'pending'))
        if not existing_review:
            db.add(ProfileReview(user_id=pending.id, type='bonus',
                                 payload={'bonus_points': 5, 'bonus_type': 'minority'},
                                 status='pending'))
            if pending.profile:
                pending.profile.bonus_review_status = 'pending'
                pending.profile.bonus_points = 5
                pending.profile.bonus_type = 'minority'

        published_title = '2026 年招生政策与志愿填报提醒（演示）'
        if not db.scalar(select(Announcement).where(Announcement.title == published_title)):
            db.add(Announcement(
                category='政策公告', title=published_title,
                summary='演示公告：请以省考试院和高校当年公布的信息为准。',
                source='SunPath 演示数据', source_url='https://example.edu.cn/policy',
                tags=['演示', '政策'], publish_date='2026-12-04', status='published',
                author_id=admin.id, published_at=utcnow()))
        draft_title = '演示：待发布公告（可点发布）'
        if not db.scalar(select(Announcement).where(Announcement.title == draft_title)):
            db.add(Announcement(
                category='院校宣讲', title=draft_title,
                summary='这是一条草稿，运营在「内容发布」里点发布后会出现在前台公告列表。',
                source='SunPath 演示数据', source_url='', tags=['演示', '草稿'],
                publish_date='2026-12-04', status='draft', author_id=admin.id))

        charter_title = '浙江大学 2026 年招生章程（演示）'
        if not db.scalar(select(AdmissionCharter).where(AdmissionCharter.title == charter_title)):
            db.add(AdmissionCharter(
                university_id=university.id, year=2026, title=charter_title,
                content='演示章程正文：招生计划、选科要求与录取规则以学校官方发布为准。',
                attachment_url='https://example.edu.cn/zju-2026.pdf',
                status='published', author_id=admin.id, published_at=utcnow()))
        draft_charter_title = '浙江大学 2026 年招生章程（修订草稿，演示）'
        if not db.scalar(select(AdmissionCharter).where(AdmissionCharter.title == draft_charter_title)):
            db.add(AdmissionCharter(
                university_id=university.id, year=2026, title=draft_charter_title,
                content='演示草稿：发布后前台会切到这一版。',
                status='draft', author_id=admin.id))

        db.commit()
        print('D5 demo data ready:')
        print(f'  admin   demo@sunpath.cn / Sunpath2026!')
        print(f'  campus  {CAMPUS_EMAIL} / {CAMPUS_PASSWORD}  -> 浙江大学')
        print(f'  pending {PENDING_EMAIL} / {PENDING_PASSWORD} -> 待审核申请 + 待审加分')


if __name__ == '__main__':
    main()
