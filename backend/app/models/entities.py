from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, ForeignKey, JSON, DateTime, UniqueConstraint, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

def utcnow():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(40))
    password_hash: Mapped[str] = mapped_column(String(256))
    token_version: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    profile: Mapped['Profile | None'] = relationship(back_populates='user', cascade='all, delete-orphan', uselist=False)
    # RBAC：一个用户可挂多个角色；院校管理员额外绑定 university_id
    role_links: Mapped[list['UserRole']] = relationship(
        back_populates='user', cascade='all, delete-orphan', lazy='selectin',
        foreign_keys='UserRole.user_id')

    @property
    def roles(self) -> list[str]:
        return sorted({link.role_code for link in self.role_links if link.role_code})

    @property
    def university_id(self) -> int | None:
        for link in self.role_links:
            if link.role_code == 'university' and link.university_id:
                return link.university_id
        return None

class Profile(Base):
    __tablename__ = 'profiles'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), unique=True)
    province: Mapped[str] = mapped_column(String(20))
    exam_year: Mapped[int] = mapped_column(Integer)
    score: Mapped[int] = mapped_column(Integer)
    rank: Mapped[int] = mapped_column(Integer)
    subjects: Mapped[list] = mapped_column(JSON)
    regions: Mapped[list] = mapped_column(JSON)
    majors: Mapped[list] = mapped_column(JSON)
    # v2: 偏好与决策维度（全部可空；缺失时按一期行为回退）
    priority_mode: Mapped[str | None] = mapped_column(String(10), default='balanced')      # school / balanced / major
    interests: Mapped[dict | None] = mapped_column(JSON, default=None)                      # RIASEC {R,I,A,S,E,C}
    budget_total: Mapped[int | None] = mapped_column(Integer, default=None)                  # 四年总预算（元）
    physical: Mapped[dict | None] = mapped_column(JSON, default=None)                        # 体检项
    intent_types: Mapped[list | None] = mapped_column(JSON, default=None)                    # 强基/综评/专项...
    subscription: Mapped[dict | None] = mapped_column(JSON, default=None)                     # 订阅偏好（征集提醒/政策/宣讲、渠道、提前天数）
    # v3: 加分与专项资格（只登记，不自动改变位次；以省考试院认定为准）
    bonus_points: Mapped[int | None] = mapped_column(Integer, default=0)                      # 政策性加分分值 0–20
    bonus_type: Mapped[str | None] = mapped_column(String(30), default='none')                 # 加分类型枚举键
    special_programs: Mapped[list | None] = mapped_column(JSON, default=None)                 # 国家专项/地方专项/高校专项
    bonus_review_status: Mapped[str] = mapped_column(String(20), default='none')              # none/pending/approved/rejected
    special_review_status: Mapped[str] = mapped_column(String(20), default='none')
    user: Mapped['User'] = relationship(back_populates='profile')

class University(Base):
    __tablename__ = 'universities'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    city: Mapped[str] = mapped_column(String(30))
    region: Mapped[str] = mapped_column(String(20))
    level: Mapped[str] = mapped_column(String(30))
    category: Mapped[str] = mapped_column(String(30))
    description: Mapped[str] = mapped_column(String(500))
    initials: Mapped[str] = mapped_column(String(6))
    color: Mapped[str] = mapped_column(String(12))
    # v2: 院校维度（由 level_scores.json / city_tiers.json 映射，不全为数据事实）
    level_tier: Mapped[int | None] = mapped_column(Integer, default=None)                   # 0-100，内部排序用
    city_tier: Mapped[int | None] = mapped_column(Integer, default=None)                    # 1 一线 / 2 新一线 / 3 二线 / 4 三线及以下
    transfer_friendly: Mapped[int | None] = mapped_column(Integer, default=None)            # 1 严格 / 2 一般 / 3 宽松；null=未收录
    transfer_notes: Mapped[str | None] = mapped_column(String(300), default=None)
    transfer_source_url: Mapped[str | None] = mapped_column(String(500), default=None)
    transfer_year: Mapped[int | None] = mapped_column(Integer, default=None)
    official_url: Mapped[str | None] = mapped_column(String(500), default=None)             # 本科招生网/招生章程
    owner_user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True, index=True)  # 院校管理员
    status: Mapped[str] = mapped_column(String(20), default='published', index=True)        # published / offline
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    groups: Mapped[list['MajorGroup']] = relationship(back_populates='university')

class Role(Base):
    __tablename__ = 'roles'
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(40))
    description: Mapped[str | None] = mapped_column(String(200), default=None)

class UserRole(Base):
    __tablename__ = 'user_roles'
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), primary_key=True)
    role_code: Mapped[str] = mapped_column(String(20), primary_key=True)
    university_id: Mapped[int | None] = mapped_column(ForeignKey('universities.id'), nullable=True, default=None)
    granted_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True, default=None)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    user: Mapped['User'] = relationship(back_populates='role_links', foreign_keys=[user_id])

class UniversityApplication(Base):
    """院校招生账号申请：候选账号提交，运营/管理员审核后绑定院校。"""
    __tablename__ = 'university_applications'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    university_id: Mapped[int] = mapped_column(ForeignKey('universities.id'), index=True)
    university_name: Mapped[str] = mapped_column(String(80))
    license_no: Mapped[str] = mapped_column(String(80))
    contact_name: Mapped[str] = mapped_column(String(40))
    contact_phone: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), default='pending', index=True)           # pending / approved / rejected
    remark: Mapped[str | None] = mapped_column(String(200), default=None)
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class ScoreImportBatch(Base):
    """成绩 CSV 导入批次：先预览校验，再确认写入档案。"""
    __tablename__ = 'score_import_batches'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    filename: Mapped[str] = mapped_column(String(120))
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0)
    invalid_rows: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default='previewed')                     # previewed / committed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    committed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

class ScoreImportRow(Base):
    __tablename__ = 'score_import_rows'
    id: Mapped[int] = mapped_column(primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey('score_import_batches.id'), index=True)
    row_no: Mapped[int] = mapped_column(Integer)
    data: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(10), default='valid')                         # valid / invalid
    errors: Mapped[list] = mapped_column(JSON, default=list)

class ProfileReview(Base):
    """加分/专项资格审核：payload 保存提交时的快照，通过后才写回 Profile。"""
    __tablename__ = 'profile_reviews'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    type: Mapped[str] = mapped_column(String(20))                                            # bonus / special
    payload: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), default='pending', index=True)           # pending / approved / rejected
    remark: Mapped[str | None] = mapped_column(String(200), default=None)
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class Announcement(Base):
    """后台发布的通知公告；前台只展示 published，历史静态 JSON 继续作为只读补充。"""
    __tablename__ = 'announcements'
    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(20), index=True)
    title: Mapped[str] = mapped_column(String(120))
    summary: Mapped[str] = mapped_column(String(500))
    source: Mapped[str | None] = mapped_column(String(80), default=None)
    source_url: Mapped[str | None] = mapped_column(String(500), default=None)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    publish_date: Mapped[str] = mapped_column(String(10), index=True)                        # YYYY-MM-DD
    status: Mapped[str] = mapped_column(String(20), default='draft', index=True)             # draft / published / offline
    author_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

class AdmissionCharter(Base):
    """招生章程/招生计划发布：按院校+年份保留多个版本，前台取最新已发布版本。"""
    __tablename__ = 'admission_charters'
    id: Mapped[int] = mapped_column(primary_key=True)
    university_id: Mapped[int] = mapped_column(ForeignKey('universities.id'), index=True)
    year: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(120))
    content: Mapped[str | None] = mapped_column(String(5000), default=None)
    attachment_url: Mapped[str | None] = mapped_column(String(500), default=None)
    status: Mapped[str] = mapped_column(String(20), default='draft', index=True)             # draft / published / offline
    author_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

class MajorGroup(Base):
    __tablename__ = 'major_groups'
    id: Mapped[int] = mapped_column(primary_key=True)
    university_id: Mapped[int] = mapped_column(ForeignKey('universities.id'), index=True)
    code: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(80))
    majors: Mapped[list] = mapped_column(JSON)
    required_subjects: Mapped[list] = mapped_column(JSON)
    tuition: Mapped[int] = mapped_column(Integer)
    # v2: 预算维度
    tuition_type: Mapped[str | None] = mapped_column(String(20), default=None)               # 公办 / 民办 / 中外合作
    accommodation: Mapped[int | None] = mapped_column(Integer, default=None)                # 元/年
    duration_years: Mapped[int | None] = mapped_column(Integer, default=4)
    major_category: Mapped[str | None] = mapped_column(String(20), default=None)            # 教育部 13 门类之一
    degree_type: Mapped[str | None] = mapped_column(String(20), default=None)
    cost_source_url: Mapped[str | None] = mapped_column(String(500), default=None)
    cost_year: Mapped[int | None] = mapped_column(Integer, default=None)
    university: Mapped['University'] = relationship(back_populates='groups')
    admissions: Mapped[list['Admission']] = relationship(back_populates='group')
    enrollments: Mapped[list['Enrollment']] = relationship(back_populates='group')

class Admission(Base):
    __tablename__ = 'admissions'
    __table_args__ = (UniqueConstraint('group_id', 'province', 'year'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey('major_groups.id'), index=True)
    province: Mapped[str] = mapped_column(String(20), index=True)
    year: Mapped[int] = mapped_column(Integer)
    min_score: Mapped[int] = mapped_column(Integer)
    min_rank: Mapped[int] = mapped_column(Integer)
    group: Mapped['MajorGroup'] = relationship(back_populates='admissions')

class Enrollment(Base):
    __tablename__ = 'enrollments'
    __table_args__ = (UniqueConstraint('group_id', 'province', 'year'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey('major_groups.id'), index=True)
    province: Mapped[str] = mapped_column(String(20), index=True)
    year: Mapped[int] = mapped_column(Integer)
    count: Mapped[int] = mapped_column(Integer)
    group: Mapped['MajorGroup'] = relationship(back_populates='enrollments')

class Plan(Base):
    __tablename__ = 'plans'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    name: Mapped[str] = mapped_column(String(80))
    items: Mapped[list] = mapped_column(JSON)
    profile_snapshot: Mapped[dict] = mapped_column(JSON)
    # v2: 决策快照（历史方案照原样展示，不因新逻辑被重新解释）
    mode: Mapped[str | None] = mapped_column(String(10), default=None)
    weights_snapshot: Mapped[dict | None] = mapped_column(JSON, default=None)
    budget_snapshot: Mapped[dict | None] = mapped_column(JSON, default=None)
    # v3: 批次与填报状态（提交/撤回/幂等）
    batch: Mapped[str | None] = mapped_column(String(20), default='本科批')
    status: Mapped[str] = mapped_column(String(20), default='draft')          # draft / submitted
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    idempotency_key: Mapped[str | None] = mapped_column(String(64), default=None, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Favorite(Base):
    """院校收藏（FR-M5-05）。"""
    __tablename__ = 'favorites'
    __table_args__ = (UniqueConstraint('user_id', 'university_id'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    university_id: Mapped[int] = mapped_column(ForeignKey('universities.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    """登录与敏感操作审计（FR-M1-05）。只记动作与目标，不记密码/密钥/正文。"""
    __tablename__ = 'audit_logs'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), index=True, default=None)
    action: Mapped[str] = mapped_column(String(40), index=True)
    target: Mapped[str | None] = mapped_column(String(80), default=None)
    detail: Mapped[dict | None] = mapped_column(JSON, default=None)
    ip: Mapped[str | None] = mapped_column(String(45), default=None)
    user_agent: Mapped[str | None] = mapped_column(String(200), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class RealAdmission(Base):
    """官方真实投档数据（与一期模拟数据物理隔离）。"""
    __tablename__ = 'real_admissions'
    __table_args__ = (
        UniqueConstraint('province', 'exam_year', 'subject_type', 'batch', 'round_no', 'group_code',
                         'group_name', 'major_name', 'school_name', 'admission_type',
                         name='uq_real_admission'),
        Index('ix_real_admission_province_year', 'province', 'exam_year'),
        Index('ix_real_admission_province_year_school', 'province', 'exam_year', 'school_name', 'min_rank'),
        Index('ix_real_admission_school', 'school_name'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    school_name: Mapped[str] = mapped_column(String(80))
    national_code: Mapped[str | None] = mapped_column(String(10), default=None)             # 教育部标识码后 5 位；无则空
    province: Mapped[str] = mapped_column(String(20))
    exam_year: Mapped[int] = mapped_column(Integer)
    subject_type: Mapped[str] = mapped_column(String(20))                                   # 历史类/物理类/综合改革/理工/文史
    admission_type: Mapped[str | None] = mapped_column(String(20), default=None)
    batch: Mapped[str | None] = mapped_column(String(30), default=None)
    round_no: Mapped[str | None] = mapped_column(String(20), default=None)                  # 首次投档/第2次志愿/征集
    group_code: Mapped[str | None] = mapped_column(String(30), default=None)
    group_name: Mapped[str | None] = mapped_column(String(120), default=None)
    major_name: Mapped[str | None] = mapped_column(String(120), default=None)
    min_score: Mapped[int | None] = mapped_column(Integer, default=None)
    min_rank: Mapped[int | None] = mapped_column(Integer, default=None)
    max_score: Mapped[int | None] = mapped_column(Integer, default=None)
    avg_score: Mapped[int | None] = mapped_column(Integer, default=None)
    actual_count: Mapped[int | None] = mapped_column(Integer, default=None)
    plan_count: Mapped[int | None] = mapped_column(Integer, default=None)
    required_subjects: Mapped[str | None] = mapped_column(String(120), default=None)
    source_url: Mapped[str] = mapped_column(String(500))
    published_at: Mapped[str | None] = mapped_column(String(20), default=None)              # 官方发布时间（从公告/URL解析）
    fetched_at: Mapped[str] = mapped_column(String(30))                                     # 抓取/导入时间 ISO8601
    content_sha256: Mapped[str] = mapped_column(String(64))                                 # 源文件哈希
    parser_version: Mapped[str] = mapped_column(String(30))
    doc_status: Mapped[str] = mapped_column(String(20))
    note: Mapped[str | None] = mapped_column(String(500), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DataVersion(Base):
    """数据集版本台账：每个官方文件一行，附件哈希变化即视为官方修订。"""
    __tablename__ = 'data_versions'
    id: Mapped[int] = mapped_column(primary_key=True)
    dataset: Mapped[str] = mapped_column(String(40), index=True)                            # 投档线 / 一分一段 / 招生计划 / 选科要求 / 高校名单
    province: Mapped[str | None] = mapped_column(String(20), default=None)
    exam_year: Mapped[int | None] = mapped_column(Integer, default=None)
    source_url: Mapped[str] = mapped_column(String(500))
    attachment_url: Mapped[str | None] = mapped_column(String(500), default=None)
    published_at: Mapped[str | None] = mapped_column(String(20), default=None)
    fetched_at: Mapped[str] = mapped_column(String(30))
    content_sha256: Mapped[str] = mapped_column(String(64))
    parser_version: Mapped[str] = mapped_column(String(30))
    doc_status: Mapped[str] = mapped_column(String(20))
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)
    row_count: Mapped[int | None] = mapped_column(Integer, default=None)
    note: Mapped[str | None] = mapped_column(String(200), default=None)
    # v3: 数据版本审核与发布（FR-M3-05）：pending / approved / rejected
    review_status: Mapped[str] = mapped_column(String(20), default='pending')
    reviewed_by: Mapped[str | None] = mapped_column(String(254), default=None)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    review_note: Mapped[str | None] = mapped_column(String(200), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MajorCatalog(Base):
    """专业卡：学什么 / 适合谁 / 难在哪 / 去哪里。内容自撰，标注来源与截止时间。"""
    __tablename__ = 'major_catalog'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    code: Mapped[str | None] = mapped_column(String(20), default=None)
    category: Mapped[str] = mapped_column(String(20))                                       # 13 门类
    major_class: Mapped[str | None] = mapped_column(String(40), default=None)
    study_what: Mapped[str] = mapped_column(String(200))
    fit_for: Mapped[str] = mapped_column(String(200))
    hard_where: Mapped[str] = mapped_column(String(200))
    career_where: Mapped[str] = mapped_column(String(200))
    riasec_main: Mapped[list | None] = mapped_column(JSON, default=None)
    riasec_secondary: Mapped[list | None] = mapped_column(JSON, default=None)
    source: Mapped[str] = mapped_column(String(120))
    as_of: Mapped[str] = mapped_column(String(20))
    # D6: 专业目录维护与版本（FR-M3-02）
    status: Mapped[str] = mapped_column(String(20), default='published')
    version: Mapped[int] = mapped_column(Integer, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class EmploymentSummary(Base):
    """毕业去向摘要（人工摘录，必须带来源/年份/口径）。"""
    __tablename__ = 'employment_summaries'
    __table_args__ = (UniqueConstraint('university_id', 'year'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    university_id: Mapped[int] = mapped_column(ForeignKey('universities.id'), index=True)
    year: Mapped[int] = mapped_column(Integer)                                              # 届别，如 2025
    destination_rate: Mapped[float | None] = mapped_column(Float, default=None)             # 毕业去向落实率 %
    further_study_rate: Mapped[float | None] = mapped_column(Float, default=None)           # 升学率 %
    top_industries: Mapped[list | None] = mapped_column(JSON, default=None)
    top_regions: Mapped[list | None] = mapped_column(JSON, default=None)
    salary: Mapped[int | None] = mapped_column(Integer, default=None)                       # 月薪（元），可空
    key_employers: Mapped[list | None] = mapped_column(JSON, default=None)
    metric_definition: Mapped[str | None] = mapped_column(String(200), default=None)        # 口径说明
    source_url: Mapped[str] = mapped_column(String(500))
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Message(Base):
    """站内消息中心（FR-M8-03）：系统提醒与订阅推送，只存本人消息。"""
    __tablename__ = 'messages'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    type: Mapped[str] = mapped_column(String(30), index=True)          # collection/plan/policy/quality/system
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(String(500))
    link: Mapped[str | None] = mapped_column(String(200), default=None)
    dedupe_key: Mapped[str | None] = mapped_column(String(120), default=None, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class BatchConfig(Base):
    """批次与填报时间配置（FR-M10-01）：管理员可配、前端只读；日期为 YYYY-MM-DD 字符串。"""
    __tablename__ = 'batch_configs'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    fill_start: Mapped[str | None] = mapped_column(String(10), default=None)
    fill_end: Mapped[str | None] = mapped_column(String(10), default=None)
    note: Mapped[str | None] = mapped_column(String(200), default=None)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class StudyAbroadTarget(Base):
    """留学规划目标（FR-M11-01）：每用户一条；path=gaokao/post_gaokao/international。"""
    __tablename__ = 'study_abroad_targets'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), unique=True, index=True)
    region: Mapped[str] = mapped_column(String(10))
    school_id: Mapped[str] = mapped_column(String(40))
    test_type: Mapped[str] = mapped_column(String(10))
    test_score: Mapped[float] = mapped_column(Float)
    target_major: Mapped[str | None] = mapped_column(String(60), default=None)
    path: Mapped[str] = mapped_column(String(20), default='gaokao')
    gaokao_score: Mapped[float | None] = mapped_column(Float, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
