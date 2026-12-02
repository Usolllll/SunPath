# -*- coding: utf-8 -*-
"""成绩批量导入与加分/专项资格审核（D3）。

成绩导入：CSV 文本先预览（逐行校验、错误报告），确认后取最后一条有效行写入档案。
加分/专项：考生提交，运营/管理员审核；通过后才写回档案并参与推荐位次测算。
"""
import csv
import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import current_user, require_roles
from app.models.entities import Profile, ProfileReview, ScoreImportBatch, ScoreImportRow, User
from app.schemas.dto import PROVINCES, SUBJECTS, ProfileIn
from app.services import audit

router = APIRouter(tags=['成绩导入与资格审核'])
operator_admin = require_roles('operator', 'admin')

MAX_CONTENT_BYTES = 2_000_000
MAX_ROWS = 500

HEADER_ALIASES = {
    '省份': 'province', 'province': 'province',
    '年份': 'exam_year', '考试年份': 'exam_year', 'exam_year': 'exam_year',
    '总分': 'score', '成绩': 'score', 'score': 'score',
    '位次': 'rank', '排名': 'rank', 'rank': 'rank',
    '选科': 'subjects', 'subjects': 'subjects',
    '意向地区': 'regions', '地区': 'regions', 'regions': 'regions',
    '意向专业': 'majors', '专业': 'majors', 'majors': 'majors',
}
REQUIRED_FIELDS = ('province', 'exam_year', 'score', 'rank', 'subjects')
SEPARATORS = '|；;、，,'


def utcnow():
    return datetime.now(timezone.utc)


def split_values(text: str) -> list[str]:
    if not text:
        return []
    for sep in SEPARATORS[1:]:
        text = text.replace(sep, SEPARATORS[0])
    return [item.strip() for item in text.split(SEPARATORS[0]) if item.strip()]


def parse_int(value: str, field: str, errors: list) -> int | None:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        errors.append({'field': field, 'message': '必须是整数'})
        return None


def validate_row(row: dict) -> list[dict]:
    errors = []
    province = (row.get('province') or '').strip()
    if province not in PROVINCES:
        errors.append({'field': 'province', 'message': f"省份必须是：{'、'.join(PROVINCES)}"})
    year = parse_int(row.get('exam_year'), 'exam_year', errors)
    if year is not None and not 2024 <= year <= 2030:
        errors.append({'field': 'exam_year', 'message': '年份必须在 2024–2030'})
    score = parse_int(row.get('score'), 'score', errors)
    if score is not None and not 0 <= score <= 750:
        errors.append({'field': 'score', 'message': '总分必须在 0–750'})
    rank = parse_int(row.get('rank'), 'rank', errors)
    if rank is not None and not 1 <= rank <= 2_000_000:
        errors.append({'field': 'rank', 'message': '位次必须在 1–2,000,000'})
    subjects = split_values(row.get('subjects') or '')
    if len(subjects) != 3 or len(set(subjects)) != 3 or any(item not in SUBJECTS for item in subjects):
        errors.append({'field': 'subjects', 'message': '选科必须是三门不同的有效科目，用 | 或 ； 分隔'})
    regions = split_values(row.get('regions') or '')
    if len(regions) > 10 or any(len(item) > 30 for item in regions):
        errors.append({'field': 'regions', 'message': '意向地区最多 10 个，每个不超过 30 字'})
    majors = split_values(row.get('majors') or '')
    if len(majors) > 10 or any(len(item) > 30 for item in majors):
        errors.append({'field': 'majors', 'message': '意向专业最多 10 个，每个不超过 30 字'})
    return errors


def serialize_batch(batch: ScoreImportBatch) -> dict:
    return {'id': batch.id, 'filename': batch.filename, 'total_rows': batch.total_rows,
            'valid_rows': batch.valid_rows, 'invalid_rows': batch.invalid_rows,
            'status': batch.status, 'created_at': batch.created_at.isoformat() if batch.created_at else None,
            'committed_at': batch.committed_at.isoformat() if batch.committed_at else None}


def serialize_row(row: ScoreImportRow) -> dict:
    return {'row_no': row.row_no, 'data': row.data, 'status': row.status, 'errors': row.errors or []}


class ImportPreviewIn(BaseModel):
    filename: str = Field(default='成绩导入.csv', max_length=120)
    content: str = Field(min_length=1)


class ImportCommitIn(BaseModel):
    batch_id: int
    row_no: int | None = None


class ReviewSubmitIn(BaseModel):
    type: str = Field(pattern='^(bonus|special)$')
    bonus_points: int = Field(default=0, ge=0, le=20)
    bonus_type: str = Field(default='none', pattern='^(none|minority|martyr|overseas_chinese|veteran|other)$')
    special_programs: list[str] = Field(default_factory=list, max_length=3)

    @field_validator('special_programs')
    @classmethod
    def valid_programs(cls, value):
        allowed = {'国家专项', '地方专项', '高校专项'}
        if any(item not in allowed for item in value):
            raise ValueError('专项资格只能是国家专项/地方专项/高校专项')
        return list(dict.fromkeys(value))


class ReviewDecisionIn(BaseModel):
    decision: str = Field(pattern='^(approved|rejected)$')
    note: str | None = Field(default=None, max_length=200)


def serialize_review(review: ProfileReview, db: Session) -> dict:
    applicant = db.get(User, review.user_id)
    reviewer = db.get(User, review.reviewer_id) if review.reviewer_id else None
    return {'id': review.id, 'user_id': review.user_id,
            'applicant_email': applicant.email if applicant else None,
            'applicant_name': applicant.name if applicant else None,
            'type': review.type, 'payload': review.payload, 'status': review.status,
            'remark': review.remark, 'reviewer_email': reviewer.email if reviewer else None,
            'reviewed_at': review.reviewed_at.isoformat() if review.reviewed_at else None,
            'created_at': review.created_at.isoformat() if review.created_at else None}


# ---------------------------------------------------------------- 成绩导入
@router.get('/profile/import/template')
def import_template():
    content = '\ufeff省份,考试年份,总分,位次,选科,意向地区,意向专业\n浙江,2026,628,22580,物理|化学|生物,浙江|上海|江苏,计算机|电子信息\n浙江,2025,615,26100,物理|化学|生物,浙江|江苏,计算机\n'
    return Response(content=content, media_type='text/csv; charset=utf-8',
                    headers={'Content-Disposition': 'attachment; filename="score_import_template.csv"'})


@router.post('/profile/import/preview')
def preview_import(body: ImportPreviewIn, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    raw = body.content
    if len(raw.encode('utf-8')) > MAX_CONTENT_BYTES:
        raise HTTPException(413, '文件超过 2MB 限制')
    reader = csv.reader(io.StringIO(raw.lstrip('\ufeff')))
    try:
        header = next(reader)
    except StopIteration:
        raise HTTPException(422, 'CSV 内容为空') from None
    mapped = {}
    for index, name in enumerate(header):
        key = HEADER_ALIASES.get((name or '').strip().lower())
        if key and key not in mapped:
            mapped[key] = index
    missing = [field for field in REQUIRED_FIELDS if field not in mapped]
    if missing:
        raise HTTPException(422, f'缺少必填列：{", ".join(missing)}')
    batch = ScoreImportBatch(user_id=user.id, filename=body.filename.strip() or '成绩导入.csv')
    db.add(batch)
    db.flush()
    total = valid = 0
    for row_no, row in enumerate(reader, start=2):
        if not any(cell.strip() for cell in row):
            continue
        total += 1
        if total > MAX_ROWS:
            db.rollback()
            raise HTTPException(422, f'单次最多导入 {MAX_ROWS} 行')
        parsed = {}
        for field, index in mapped.items():
            parsed[field] = row[index].strip() if index < len(row) else ''
        errors = validate_row(parsed)
        if not errors:
            parsed['exam_year'] = int(parsed['exam_year'])
            parsed['score'] = int(parsed['score'])
            parsed['rank'] = int(parsed['rank'])
            parsed['subjects'] = split_values(parsed['subjects'])
            parsed['regions'] = split_values(parsed.get('regions', ''))
            parsed['majors'] = split_values(parsed.get('majors', ''))
        status = 'valid' if not errors else 'invalid'
        valid += 1 if not errors else 0
        db.add(ScoreImportRow(batch_id=batch.id, row_no=row_no, data=parsed,
                              status=status, errors=errors))
    if total == 0:
        db.rollback()
        raise HTTPException(422, 'CSV 没有数据行')
    batch.total_rows = total
    batch.valid_rows = valid
    batch.invalid_rows = total - valid
    db.flush()
    rows = db.scalars(select(ScoreImportRow).where(
        ScoreImportRow.batch_id == batch.id).order_by(ScoreImportRow.row_no)).all()
    db.commit()
    return {'batch': serialize_batch(batch), 'rows': [serialize_row(row) for row in rows]}


@router.post('/profile/import/commit')
def commit_import(body: ImportCommitIn, request: Request, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    batch = db.get(ScoreImportBatch, body.batch_id)
    if not batch or batch.user_id != user.id:
        raise HTTPException(404, '导入批次不存在')
    if batch.status != 'previewed':
        raise HTTPException(409, '该批次已提交，不能重复导入')
    query = select(ScoreImportRow).where(ScoreImportRow.batch_id == batch.id,
                                         ScoreImportRow.status == 'valid')
    if body.row_no is not None:
        query = query.where(ScoreImportRow.row_no == body.row_no)
    rows = db.scalars(query.order_by(ScoreImportRow.row_no)).all()
    if not rows:
        raise HTTPException(400, '没有可导入的有效行')
    row = rows[-1]
    data = dict(row.data)
    profile = user.profile
    fields = ['province', 'exam_year', 'score', 'rank', 'subjects', 'regions', 'majors']
    if profile:
        for field in fields:
            if field in data:
                setattr(profile, field, data[field])
    else:
        user.profile = Profile(**{field: data[field] for field in fields if field in data})
    batch.status = 'committed'
    batch.committed_at = utcnow()
    audit.log_action(db, user, 'profile.import', target=f'batch:{batch.id}',
                     detail={'row_no': row.row_no, 'valid': batch.valid_rows,
                             'invalid': batch.invalid_rows}, request=request)
    db.commit()
    db.refresh(user)
    return {'batch': serialize_batch(batch), 'row_no': row.row_no,
            'profile': ProfileIn.model_validate(user.profile).model_dump()}


@router.get('/profile/import/batches')
def import_batches(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ScoreImportBatch).where(
        ScoreImportBatch.user_id == user.id).order_by(ScoreImportBatch.id.desc()).limit(10)).all()
    return {'items': [serialize_batch(row) for row in rows]}


# ---------------------------------------------------------------- 加分/专项审核
@router.post('/profile/reviews', status_code=201)
def submit_review(body: ReviewSubmitIn, request: Request, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    if not user.profile:
        raise HTTPException(400, '请先填写考生档案')
    pending = db.scalar(select(ProfileReview).where(
        ProfileReview.user_id == user.id, ProfileReview.type == body.type,
        ProfileReview.status == 'pending'))
    if pending:
        raise HTTPException(409, '该类型已有一条待审核记录')
    if body.type == 'bonus':
        if body.bonus_points <= 0:
            raise HTTPException(422, '加分分值必须大于 0')
        payload = {'bonus_points': body.bonus_points, 'bonus_type': body.bonus_type}
        user.profile.bonus_review_status = 'pending'
    else:
        if not body.special_programs:
            raise HTTPException(422, '至少选择一个专项资格')
        payload = {'special_programs': body.special_programs}
        user.profile.special_review_status = 'pending'
    review = ProfileReview(user_id=user.id, type=body.type, payload=payload, status='pending')
    db.add(review)
    db.commit()
    db.refresh(review)
    audit.log_action(db, user, 'profile.review.submit', target=f'review:{review.id}',
                     detail={'type': review.type}, request=request)
    db.commit()
    return serialize_review(review, db)


@router.get('/profile/reviews/mine')
def my_reviews(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ProfileReview).where(
        ProfileReview.user_id == user.id).order_by(ProfileReview.id.desc())).all()
    return {'items': [serialize_review(row, db) for row in rows]}


@router.get('/ops/profile-reviews')
def list_reviews(status: str = Query('', max_length=20),
                 limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
                 _: User = Depends(operator_admin), db: Session = Depends(get_db)):
    if status and status not in ('pending', 'approved', 'rejected'):
        raise HTTPException(422, '不支持的审核状态')
    query = select(ProfileReview)
    if status:
        query = query.where(ProfileReview.status == status)
    rows = db.scalars(query.order_by(ProfileReview.id.desc()).limit(limit).offset(offset)).all()
    return {'items': [serialize_review(row, db) for row in rows], 'limit': limit, 'offset': offset}


@router.post('/ops/profile-reviews/{review_id}/review')
def review_profile(review_id: int, body: ReviewDecisionIn, request: Request,
                   reviewer: User = Depends(operator_admin), db: Session = Depends(get_db)):
    review = db.get(ProfileReview, review_id)
    if not review:
        raise HTTPException(404, '审核记录不存在')
    if review.status != 'pending':
        raise HTTPException(409, '该记录已处理')
    applicant = db.get(User, review.user_id)
    if not applicant or not applicant.profile:
        raise HTTPException(400, '申请人档案不存在')
    review.status = body.decision
    review.remark = body.note
    review.reviewer_id = reviewer.id
    review.reviewed_at = utcnow()
    profile = applicant.profile
    if body.decision == 'approved':
        if review.type == 'bonus':
            profile.bonus_points = int(review.payload.get('bonus_points') or 0)
            profile.bonus_type = review.payload.get('bonus_type') or 'other'
            profile.bonus_review_status = 'approved'
        else:
            profile.special_programs = list(review.payload.get('special_programs') or [])
            profile.special_review_status = 'approved'
    else:
        if review.type == 'bonus':
            profile.bonus_review_status = 'rejected'
        else:
            profile.special_review_status = 'rejected'
    audit.log_action(db, reviewer, f'profile.review.{body.decision}',
                     target=f'review:{review.id}',
                     detail={'type': review.type, 'applicant_id': review.user_id,
                             'note': body.note}, request=request)
    db.commit()
    db.refresh(review)
    return serialize_review(review, db)
