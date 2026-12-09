# -*- coding: utf-8 -*-
"""院校招生账号与院校库维护（D2）。

- 考生：提交院校账号申请、查看自己的申请状态；
- 运营/管理员：审核申请、维护院校库（新增/编辑/上下架）；
- 院校管理员：查看并编辑本校公开资料（只限本校）。
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import current_user, require_roles
from app.core.roles import ROLE_UNIVERSITY
from app.models.entities import University, UniversityApplication, User, UserRole
from app.schemas.dto import PROVINCES
from app.services import audit

router = APIRouter(tags=['院校账号与院校库'])

operator_admin = require_roles('operator', 'admin')
university_only = require_roles(ROLE_UNIVERSITY)

APPLICATION_STATUSES = ('pending', 'approved', 'rejected')
UNIVERSITY_STATUSES = ('published', 'offline')


def utcnow():
    return datetime.now(timezone.utc)


def _check_region(value: str) -> str:
    if value not in PROVINCES:
        raise ValueError('请选择有效的省份')
    return value


class ApplicationIn(BaseModel):
    university_id: int
    license_no: str = Field(min_length=3, max_length=80)
    contact_name: str = Field(min_length=1, max_length=40)
    contact_phone: str = Field(min_length=6, max_length=30)
    remark: str | None = Field(default=None, max_length=200)

    @field_validator('license_no', 'contact_name', 'contact_phone')
    @classmethod
    def strip_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError('不能为空')
        return value


class ReviewIn(BaseModel):
    decision: str = Field(pattern='^(approved|rejected)$')
    note: str | None = Field(default=None, max_length=200)


class UniversityCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    city: str = Field(min_length=1, max_length=30)
    region: str
    level: str = Field(default='其他', max_length=30)
    category: str = Field(default='综合类', max_length=30)
    description: str = Field(default='', max_length=500)
    initials: str | None = Field(default=None, max_length=6)
    color: str | None = Field(default=None, pattern=r'^#[0-9a-fA-F]{6}$')
    official_url: str | None = Field(default=None, max_length=500)
    status: str = Field(default='published', pattern='^(published|offline)$')

    @field_validator('region')
    @classmethod
    def valid_region(cls, value):
        return _check_region(value)

    @field_validator('name', 'city')
    @classmethod
    def strip_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError('不能为空')
        return value


class UniversityPatchIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    city: str | None = Field(default=None, min_length=1, max_length=30)
    region: str | None = None
    level: str | None = Field(default=None, max_length=30)
    category: str | None = Field(default=None, max_length=30)
    description: str | None = Field(default=None, max_length=500)
    initials: str | None = Field(default=None, max_length=6)
    color: str | None = Field(default=None, pattern=r'^#[0-9a-fA-F]{6}$')
    official_url: str | None = Field(default=None, max_length=500)
    status: str | None = Field(default=None, pattern='^(published|offline)$')

    @field_validator('region')
    @classmethod
    def valid_region(cls, value):
        return None if value is None else _check_region(value)


class UniversitySelfIn(BaseModel):
    description: str | None = Field(default=None, max_length=500)
    official_url: str | None = Field(default=None, max_length=500)


def serialize_university(university: University, db: Session) -> dict:
    owner = db.get(User, university.owner_user_id) if university.owner_user_id else None
    return {
        'id': university.id, 'name': university.name, 'city': university.city,
        'region': university.region, 'level': university.level, 'category': university.category,
        'description': university.description, 'initials': university.initials, 'color': university.color,
        'official_url': university.official_url, 'status': university.status,
        'owner_user_id': university.owner_user_id, 'owner_email': owner.email if owner else None,
        'groups': len(university.groups or []),
    }


def serialize_application(app: UniversityApplication, db: Session) -> dict:
    applicant = db.get(User, app.user_id)
    university = db.get(University, app.university_id)
    reviewer = db.get(User, app.reviewer_id) if app.reviewer_id else None
    return {
        'id': app.id, 'user_id': app.user_id,
        'applicant_email': applicant.email if applicant else None,
        'applicant_name': applicant.name if applicant else None,
        'university_id': app.university_id, 'university_name': app.university_name,
        'university_status': university.status if university else None,
        'license_no': app.license_no, 'contact_name': app.contact_name,
        'contact_phone': app.contact_phone, 'status': app.status, 'remark': app.remark,
        'reviewer_email': reviewer.email if reviewer else None,
        'reviewed_at': app.reviewed_at.isoformat() if app.reviewed_at else None,
        'created_at': app.created_at.isoformat() if app.created_at else None,
    }


# ---------------------------------------------------------------- 院校账号申请（考生）
@router.post('/university-applications', status_code=201)
def apply_university(body: ApplicationIn, request: Request,
                     user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.university_id:
        raise HTTPException(409, '当前账号已绑定院校，无需重复申请')
    pending = db.scalar(select(UniversityApplication).where(
        UniversityApplication.user_id == user.id,
        UniversityApplication.status == 'pending'))
    if pending:
        raise HTTPException(409, '已有一条待审核的申请，请等待审核结果')
    university = db.get(University, body.university_id)
    if not university:
        raise HTTPException(404, '院校不存在')
    if university.status != 'published':
        raise HTTPException(400, '该院校已下线，暂不能申请')
    application = UniversityApplication(
        user_id=user.id, university_id=university.id, university_name=university.name,
        license_no=body.license_no, contact_name=body.contact_name,
        contact_phone=body.contact_phone, remark=body.remark, status='pending')
    db.add(application)
    db.commit()
    db.refresh(application)
    audit.log_action(db, user, 'university.apply', target=f'university:{university.id}',
                     detail={'application_id': application.id}, request=request)
    db.commit()
    return serialize_application(application, db)


@router.get('/university-applications/mine')
def my_applications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(UniversityApplication).where(
        UniversityApplication.user_id == user.id).order_by(UniversityApplication.id.desc())).all()
    return {'items': [serialize_application(row, db) for row in rows]}


# ---------------------------------------------------------------- 运营审核与院校库
@router.get('/ops/university-applications')
def list_applications(status: str = Query('', max_length=20),
                      limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
                      _: User = Depends(operator_admin), db: Session = Depends(get_db)):
    if status and status not in APPLICATION_STATUSES:
        raise HTTPException(422, '不支持的申请状态')
    query = select(UniversityApplication)
    count_query = select(func.count()).select_from(UniversityApplication)
    if status:
        query = query.where(UniversityApplication.status == status)
        count_query = count_query.where(UniversityApplication.status == status)
    rows = db.scalars(query.order_by(UniversityApplication.id.desc()).limit(limit).offset(offset)).all()
    return {'items': [serialize_application(row, db) for row in rows],
            'total': int(db.scalar(count_query) or 0), 'limit': limit, 'offset': offset}


@router.post('/ops/university-applications/{application_id}/review')
def review_application(application_id: int, body: ReviewIn, request: Request,
                       reviewer: User = Depends(operator_admin), db: Session = Depends(get_db)):
    application = db.get(UniversityApplication, application_id)
    if not application:
        raise HTTPException(404, '申请不存在')
    if application.status != 'pending':
        raise HTTPException(409, '该申请已处理，不能重复审核')
    university = db.get(University, application.university_id)
    if not university:
        raise HTTPException(404, '申请对应院校不存在')
    application.status = body.decision
    application.remark = body.note
    application.reviewer_id = reviewer.id
    application.reviewed_at = utcnow()
    if body.decision == 'approved':
        if university.owner_user_id and university.owner_user_id != application.user_id:
            raise HTTPException(409, '该院校已有管理员，请先解除原绑定')
        university.owner_user_id = application.user_id
        university.reviewed_by = reviewer.id
        university.reviewed_at = utcnow()
        # 通过后账号切到院校管理员，不再保留考生菜单入口；一个账号只留一个业务角色。
        db.query(UserRole).filter(UserRole.user_id == application.user_id).delete(synchronize_session=False)
        db.flush()
        db.add(UserRole(user_id=application.user_id, role_code=ROLE_UNIVERSITY,
                        university_id=university.id, granted_by=reviewer.id))
    audit.log_action(db, reviewer, f'university_application.{body.decision}',
                     target=f'application:{application.id}',
                     detail={'university_id': application.university_id,
                             'applicant_id': application.user_id,
                             'note': body.note}, request=request)
    db.commit()
    db.refresh(application)
    return serialize_application(application, db)


@router.get('/ops/universities')
def list_universities(q: str = Query('', max_length=80), status: str = Query('', max_length=20),
                      limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
                      _: User = Depends(operator_admin), db: Session = Depends(get_db)):
    query = select(University)
    if q:
        query = query.where(University.name.contains(q))
    if status:
        if status not in UNIVERSITY_STATUSES:
            raise HTTPException(422, '不支持的院校状态')
        query = query.where(University.status == status)
    rows = db.scalars(query.order_by(University.id).limit(limit).offset(offset)).all()
    return {'items': [serialize_university(row, db) for row in rows], 'limit': limit, 'offset': offset}


@router.post('/ops/universities', status_code=201)
def create_university(body: UniversityCreateIn, request: Request,
                      admin: User = Depends(operator_admin), db: Session = Depends(get_db)):
    exists = db.scalar(select(University).where(University.name == body.name))
    if exists:
        raise HTTPException(409, '院校名称已存在')
    university = University(
        name=body.name, city=body.city, region=body.region, level=body.level,
        category=body.category, description=body.description,
        initials=body.initials or body.name[:2], color=body.color or '#326766',
        official_url=body.official_url, status=body.status,
        reviewed_by=admin.id, reviewed_at=utcnow())
    db.add(university)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, '院校名称已存在') from None
    db.refresh(university)
    audit.log_action(db, admin, 'university.create', target=f'university:{university.id}',
                     detail={'name': university.name}, request=request)
    db.commit()
    return serialize_university(university, db)


@router.put('/ops/universities/{university_id}')
def update_university(university_id: int, body: UniversityPatchIn, request: Request,
                      admin: User = Depends(operator_admin), db: Session = Depends(get_db)):
    university = db.get(University, university_id)
    if not university:
        raise HTTPException(404, '院校不存在')
    data = body.model_dump(exclude_unset=True)
    if 'name' in data:
        duplicate = db.scalar(select(University).where(
            University.name == data['name'], University.id != university_id))
        if duplicate:
            raise HTTPException(409, '院校名称已存在')
    for key, value in data.items():
        setattr(university, key, value)
    audit.log_action(db, admin, 'university.update', target=f'university:{university.id}',
                     detail={'fields': sorted(data)}, request=request)
    db.commit()
    db.refresh(university)
    return serialize_university(university, db)


# ---------------------------------------------------------------- 院校管理员（本校）
@router.get('/university/profile')
def university_profile(user: User = Depends(university_only), db: Session = Depends(get_db)):
    university = db.get(University, user.university_id) if user.university_id else None
    if not university:
        raise HTTPException(400, '当前账号未绑定院校')
    return serialize_university(university, db)


@router.put('/university/profile')
def update_university_profile(body: UniversitySelfIn, request: Request,
                              user: User = Depends(university_only), db: Session = Depends(get_db)):
    university = db.get(University, user.university_id) if user.university_id else None
    if not university:
        raise HTTPException(400, '当前账号未绑定院校')
    data = body.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(university, key, value)
    audit.log_action(db, user, 'university.self_update', target=f'university:{university.id}',
                     detail={'fields': sorted(data)}, request=request)
    db.commit()
    db.refresh(university)
    return serialize_university(university, db)
