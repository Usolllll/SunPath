# -*- coding: utf-8 -*-
"""专业目录维护（FR-M3-02）：运营/管理员维护专业卡，更新自动递增版本。

公开读取只返回 published；draft/offline 仅在后台可见。
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.entities import MajorCatalog, User
from app.services import audit

router = APIRouter(tags=['专业目录'])
operator_admin = require_roles('operator', 'admin')
STATUSES = ('draft', 'published', 'offline')


def utcnow():
    return datetime.now(timezone.utc)


class MajorIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    code: str | None = Field(default=None, max_length=20)
    category: str = Field(min_length=1, max_length=20)
    major_class: str | None = Field(default=None, max_length=40)
    study_what: str = Field(min_length=1, max_length=200)
    fit_for: str = Field(min_length=1, max_length=200)
    hard_where: str = Field(min_length=1, max_length=200)
    career_where: str = Field(min_length=1, max_length=200)
    riasec_main: list[str] = Field(default_factory=list, max_length=6)
    riasec_secondary: list[str] = Field(default_factory=list, max_length=6)
    source: str = Field(min_length=1, max_length=120)
    as_of: str = Field(min_length=1, max_length=20)
    status: str = Field(default='draft', pattern='^(draft|published|offline)$')


class MajorPatchIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    code: str | None = Field(default=None, max_length=20)
    category: str | None = Field(default=None, min_length=1, max_length=20)
    major_class: str | None = Field(default=None, max_length=40)
    study_what: str | None = Field(default=None, min_length=1, max_length=200)
    fit_for: str | None = Field(default=None, min_length=1, max_length=200)
    hard_where: str | None = Field(default=None, min_length=1, max_length=200)
    career_where: str | None = Field(default=None, min_length=1, max_length=200)
    riasec_main: list[str] | None = Field(default=None, max_length=6)
    riasec_secondary: list[str] | None = Field(default=None, max_length=6)
    source: str | None = Field(default=None, min_length=1, max_length=120)
    as_of: str | None = Field(default=None, min_length=1, max_length=20)
    status: str | None = Field(default=None, pattern='^(draft|published|offline)$')


def serialize_major(card: MajorCatalog) -> dict:
    return {
        'id': card.id, 'name': card.name, 'code': card.code, 'category': card.category,
        'major_class': card.major_class, 'study_what': card.study_what, 'fit_for': card.fit_for,
        'hard_where': card.hard_where, 'career_where': card.career_where,
        'riasec_main': list(card.riasec_main or []), 'riasec_secondary': list(card.riasec_secondary or []),
        'source': card.source, 'as_of': card.as_of, 'status': card.status,
        'version': card.version, 'updated_at': card.updated_at.isoformat() if card.updated_at else None,
    }


@router.get('/ops/majors')
def list_majors(q: str = Query('', max_length=80), status: str = Query('', max_length=20),
                limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
                _: User = Depends(operator_admin), db: Session = Depends(get_db)):
    if status and status not in STATUSES:
        raise HTTPException(422, '不支持的专业状态')
    query = select(MajorCatalog)
    count_query = select(func.count()).select_from(MajorCatalog)
    if q:
        query = query.where(MajorCatalog.name.contains(q))
        count_query = count_query.where(MajorCatalog.name.contains(q))
    if status:
        query = query.where(MajorCatalog.status == status)
        count_query = count_query.where(MajorCatalog.status == status)
    rows = db.scalars(query.order_by(MajorCatalog.category, MajorCatalog.name)
                      .limit(limit).offset(offset)).all()
    return {'items': [serialize_major(row) for row in rows],
            'total': int(db.scalar(count_query) or 0), 'limit': limit, 'offset': offset}


@router.post('/ops/majors', status_code=201)
def create_major(body: MajorIn, request: Request,
                 operator: User = Depends(operator_admin), db: Session = Depends(get_db)):
    if db.scalar(select(MajorCatalog).where(MajorCatalog.name == body.name)):
        raise HTTPException(409, '专业名称已存在')
    card = MajorCatalog(name=body.name, code=body.code, category=body.category,
                        major_class=body.major_class, study_what=body.study_what,
                        fit_for=body.fit_for, hard_where=body.hard_where,
                        career_where=body.career_where, riasec_main=body.riasec_main or [],
                        riasec_secondary=body.riasec_secondary or [],
                        source=body.source, as_of=body.as_of, status=body.status, version=1)
    db.add(card)
    db.flush()
    audit.log_action(db, operator, 'major.create', target=f'major:{card.id}',
                     detail={'name': card.name, 'status': card.status}, request=request)
    db.commit()
    db.refresh(card)
    return serialize_major(card)


@router.put('/ops/majors/{major_id}')
def update_major(major_id: int, body: MajorPatchIn, request: Request,
                 operator: User = Depends(operator_admin), db: Session = Depends(get_db)):
    card = db.get(MajorCatalog, major_id)
    if not card:
        raise HTTPException(404, '专业不存在')
    payload = body.model_dump(exclude_unset=True)
    if 'name' in payload and payload['name'] != card.name:
        conflict = db.scalar(select(MajorCatalog).where(MajorCatalog.name == payload['name']))
        if conflict and conflict.id != card.id:
            raise HTTPException(409, '专业名称已存在')
    for field, value in payload.items():
        if field in ('riasec_main', 'riasec_secondary'):
            value = value or []
        setattr(card, field, value)
    card.version = (card.version or 1) + 1
    card.updated_at = utcnow()
    audit.log_action(db, operator, 'major.update', target=f'major:{card.id}',
                     detail={'name': card.name, 'status': card.status, 'version': card.version}, request=request)
    db.commit()
    db.refresh(card)
    return serialize_major(card)
