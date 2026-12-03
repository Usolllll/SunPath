# -*- coding: utf-8 -*-
"""后台内容发布（D4）：公告与招生章程/计划。

- 运营/管理员：创建、编辑、发布、下线；
- 前台公告接口只返回 published；招生章程按院校+年份取最新已发布版本。
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import current_user, require_roles
from app.models.entities import AdmissionCharter, Announcement, University, User
from app.services import audit

router = APIRouter(tags=['内容发布'])
operator_admin = require_roles('operator', 'admin')

STATUSES = ('draft', 'published', 'offline')


def utcnow():
    return datetime.now(timezone.utc)


def _date(value: str) -> str:
    try:
        datetime.strptime(value, '%Y-%m-%d')
    except (TypeError, ValueError):
        raise ValueError('日期格式必须是 YYYY-MM-DD') from None
    return value


class AnnouncementIn(BaseModel):
    category: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=120)
    summary: str = Field(min_length=1, max_length=500)
    source: str | None = Field(default=None, max_length=80)
    source_url: str | None = Field(default=None, max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=5)
    publish_date: str = Field(min_length=10, max_length=10)
    status: str = Field(default='draft', pattern='^(draft|published|offline)$')

    @field_validator('publish_date')
    @classmethod
    def valid_date(cls, value):
        return _date(value)


class AnnouncementPatchIn(BaseModel):
    category: str | None = Field(default=None, min_length=1, max_length=20)
    title: str | None = Field(default=None, min_length=1, max_length=120)
    summary: str | None = Field(default=None, min_length=1, max_length=500)
    source: str | None = Field(default=None, max_length=80)
    source_url: str | None = Field(default=None, max_length=500)
    tags: list[str] | None = Field(default=None, max_length=5)
    publish_date: str | None = Field(default=None, min_length=10, max_length=10)
    status: str | None = Field(default=None, pattern='^(draft|published|offline)$')

    @field_validator('publish_date')
    @classmethod
    def valid_date(cls, value):
        return None if value is None else _date(value)


class CharterIn(BaseModel):
    university_id: int
    year: int = Field(ge=2024, le=2030)
    title: str = Field(min_length=1, max_length=120)
    content: str | None = Field(default=None, max_length=5000)
    attachment_url: str | None = Field(default=None, max_length=500)
    status: str = Field(default='draft', pattern='^(draft|published|offline)$')


class CharterPatchIn(BaseModel):
    year: int | None = Field(default=None, ge=2024, le=2030)
    title: str | None = Field(default=None, min_length=1, max_length=120)
    content: str | None = Field(default=None, max_length=5000)
    attachment_url: str | None = Field(default=None, max_length=500)
    status: str | None = Field(default=None, pattern='^(draft|published|offline)$')


def serialize_announcement(row: Announcement, db: Session) -> dict:
    author = db.get(User, row.author_id) if row.author_id else None
    return {
        'id': row.id, 'category': row.category, 'title': row.title, 'summary': row.summary,
        'source': row.source, 'source_url': row.source_url, 'tags': list(row.tags or []),
        'publish_date': row.publish_date, 'status': row.status,
        'author_email': author.email if author else None,
        'published_at': row.published_at.isoformat() if row.published_at else None,
        'created_at': row.created_at.isoformat() if row.created_at else None,
        'updated_at': row.updated_at.isoformat() if row.updated_at else None,
    }


def serialize_charter(row: AdmissionCharter, db: Session) -> dict:
    university = db.get(University, row.university_id)
    author = db.get(User, row.author_id) if row.author_id else None
    return {
        'id': row.id, 'university_id': row.university_id,
        'university_name': university.name if university else None,
        'year': row.year, 'title': row.title, 'content': row.content,
        'attachment_url': row.attachment_url, 'status': row.status,
        'author_email': author.email if author else None,
        'published_at': row.published_at.isoformat() if row.published_at else None,
        'created_at': row.created_at.isoformat() if row.created_at else None,
        'updated_at': row.updated_at.isoformat() if row.updated_at else None,
    }


@router.get('/ops/announcements')
def list_announcements(status: str = Query('', max_length=20),
                       limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
                       _: User = Depends(operator_admin), db: Session = Depends(get_db)):
    query = select(Announcement)
    if status:
        if status not in STATUSES:
            raise HTTPException(422, '不支持的公告状态')
        query = query.where(Announcement.status == status)
    rows = db.scalars(query.order_by(Announcement.id.desc()).limit(limit).offset(offset)).all()
    return {'items': [serialize_announcement(row, db) for row in rows]}


@router.post('/ops/announcements', status_code=201)
def create_announcement(body: AnnouncementIn, request: Request,
                        admin: User = Depends(operator_admin), db: Session = Depends(get_db)):
    row = Announcement(
        category=body.category, title=body.title, summary=body.summary,
        source=body.source, source_url=body.source_url, tags=body.tags,
        publish_date=body.publish_date, status=body.status, author_id=admin.id,
        published_at=utcnow() if body.status == 'published' else None)
    db.add(row)
    db.commit()
    db.refresh(row)
    audit.log_action(db, admin, 'announcement.create', target=f'announcement:{row.id}',
                     detail={'title': row.title, 'status': row.status}, request=request)
    db.commit()
    return serialize_announcement(row, db)


@router.put('/ops/announcements/{announcement_id}')
def update_announcement(announcement_id: int, body: AnnouncementPatchIn, request: Request,
                        admin: User = Depends(operator_admin), db: Session = Depends(get_db)):
    row = db.get(Announcement, announcement_id)
    if not row:
        raise HTTPException(404, '公告不存在')
    data = body.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(row, key, value)
    if data.get('status') == 'published' and not row.published_at:
        row.published_at = utcnow()
    row.author_id = admin.id
    audit.log_action(db, admin, 'announcement.update', target=f'announcement:{row.id}',
                     detail={'fields': sorted(data), 'status': row.status}, request=request)
    db.commit()
    db.refresh(row)
    return serialize_announcement(row, db)


@router.get('/ops/charters')
def list_charters(university_id: int | None = Query(None), year: int | None = Query(None),
                  status: str = Query('', max_length=20),
                  _: User = Depends(operator_admin), db: Session = Depends(get_db)):
    query = select(AdmissionCharter)
    if university_id is not None:
        query = query.where(AdmissionCharter.university_id == university_id)
    if year is not None:
        query = query.where(AdmissionCharter.year == year)
    if status:
        if status not in STATUSES:
            raise HTTPException(422, '不支持的章程状态')
        query = query.where(AdmissionCharter.status == status)
    rows = db.scalars(query.order_by(AdmissionCharter.id.desc())).all()
    return {'items': [serialize_charter(row, db) for row in rows]}


@router.post('/ops/charters', status_code=201)
def create_charter(body: CharterIn, request: Request,
                   admin: User = Depends(operator_admin), db: Session = Depends(get_db)):
    if not db.get(University, body.university_id):
        raise HTTPException(404, '院校不存在')
    row = AdmissionCharter(
        university_id=body.university_id, year=body.year, title=body.title,
        content=body.content, attachment_url=body.attachment_url, status=body.status,
        author_id=admin.id, published_at=utcnow() if body.status == 'published' else None)
    db.add(row)
    db.commit()
    db.refresh(row)
    audit.log_action(db, admin, 'charter.create', target=f'charter:{row.id}',
                     detail={'university_id': row.university_id, 'year': row.year,
                             'status': row.status}, request=request)
    db.commit()
    return serialize_charter(row, db)


@router.put('/ops/charters/{charter_id}')
def update_charter(charter_id: int, body: CharterPatchIn, request: Request,
                   admin: User = Depends(operator_admin), db: Session = Depends(get_db)):
    row = db.get(AdmissionCharter, charter_id)
    if not row:
        raise HTTPException(404, '章程不存在')
    data = body.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(row, key, value)
    if data.get('status') == 'published' and not row.published_at:
        row.published_at = utcnow()
    row.author_id = admin.id
    audit.log_action(db, admin, 'charter.update', target=f'charter:{row.id}',
                     detail={'fields': sorted(data), 'status': row.status}, request=request)
    db.commit()
    db.refresh(row)
    return serialize_charter(row, db)


@router.get('/charters/{university_id}')
def public_charter(university_id: int, year: int | None = Query(None),
                   _: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(AdmissionCharter).where(
        AdmissionCharter.university_id == university_id,
        AdmissionCharter.status == 'published')
    if year is not None:
        query = query.where(AdmissionCharter.year == year)
    row = db.scalars(query.order_by(AdmissionCharter.year.desc(),
                                    AdmissionCharter.published_at.desc(),
                                    AdmissionCharter.id.desc())).first()
    if not row:
        raise HTTPException(404, '该院校暂无已发布的招生章程')
    return serialize_charter(row, db)
