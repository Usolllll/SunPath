export type PriorityMode = "school" | "balanced" | "major";
export interface Weights {
  school: number;
  major: number;
  fit: number;
}
export interface PhysicalInfo {
  color_weak?: boolean;
  color_blind?: boolean;
  naked_vision?: number | null;
  corrected_vision?: number | null;
  hearing?: boolean;
  smell?: boolean;
  hbsag?: boolean;
}
export interface Profile {
  province: string;
  exam_year: number;
  score: number;
  rank: number;
  subjects: string[];
  regions: string[];
  majors: string[];
  // v2 决策维度（全部可选，缺省不改变一期行为）
  priority_mode?: PriorityMode;
  budget_total?: number | null;
  interests?: Partial<Record<"R" | "I" | "A" | "S" | "E" | "C", number>> | null;
  physical?: PhysicalInfo | null;
  intent_types?: string[] | null;
  /** v3 加分与专项资格：只登记，不自动折算位次（省考试院认定为准） */
  bonus_points?: number;
  bonus_type?: "none" | "minority" | "martyr" | "overseas_chinese" | "veteran" | "other";
  special_programs?: string[];
  /** D3 审核状态：只有 approved 的加分参与推荐位次测算 */
  bonus_review_status?: "none" | "pending" | "approved" | "rejected";
  special_review_status?: "none" | "pending" | "approved" | "rejected";
}
export interface User {
  id: number;
  email: string;
  name: string;
  profile: Profile | null;
  roles?: string[];
  university_id?: number | null;
}
export type Risk = "reach" | "steady" | "safe";
/**
 * 官方真实投档核对信息（来自省考试院公开投档文件）。
 * 推荐结果为模拟样本时 official 为 null 属正常情况，界面只低调提示"官方数据未收录"，不报错、不推测。
 */
export interface OfficialCheck {
  exam_year: number;
  subject_type?: string | null;
  group_name?: string | null;
  major_name?: string | null;
  min_score?: number | null;
  min_rank?: number | null;
  source_url?: string | null;
  published_at?: string | null;
  data_label?: string;
}
/** 官方数据版本（每省每次导入一个版本，含公告来源与哈希校验记录） */
export interface RealDataVersion {
  dataset: string;
  row_count: number | null;
  published_at: string | null;
  source_url: string | null;
  fetched_at: string | null;
  doc_status: string | null;
}
export interface RealDataProvinceSummary {
  province: string;
  rows: number;
  schools: number;
  years: number[];
  published_at: string | null;
  versions: RealDataVersion[];
}
/** GET /real-data/summary：官方真实投档数据新鲜度 */
export interface RealDataSummary {
  total_rows: number;
  provinces: RealDataProvinceSummary[];
  note: string;
  disclaimer: string;
}
/** GET /real-data/rows：官方真实投档明细（真实数据，与模拟样本库物理隔离） */
export interface RealDataRow {
  id: number;
  school_name: string;
  exam_year: number;
  subject_type: string | null;
  batch: string | null;
  round_no: string | null;
  group_name: string | null;
  major_name: string | null;
  min_score: number | null;
  min_rank: number | null;
  required_subjects: string | null;
  source_url: string | null;
  published_at: string | null;
}
export interface RealDataRows {
  total: number;
  items: RealDataRow[];
  note?: string;
}
/** GET /real-data/school：单校官方投档核对 */
export interface RealDataSchool {
  school_name: string;
  official: OfficialCheck | null;
  recent_rows: RealDataRow[];
  disclaimer: string;
}
export interface University {
  id: number;
  name: string;
  city: string;
  region: string;
  level: string;
  category: string;
  description: string;
  initials: string;
  color: string;
  // v2 院校维度（未收录时为 null，不猜测）
  level_tier?: number | null;
  city_tier?: number | null;
  transfer_friendly?: number | null;
  transfer_notes?: string | null;
  transfer_year?: number | null;
  official_url?: string | null;
}
/** 四年总成本估算（学费 + 住宿费 + 城市等级生活费估算） */
export interface CostEstimate {
  tuition: number;
  accommodation: number;
  living: number;
  years: number;
  annual: number;
  total: number;
  note: string;
}
export interface Group {
  id: number;
  code: string;
  name: string;
  majors: string[];
  required_subjects: string[];
  tuition: number;
  university: University;
  province: string;
  year: number;
  seats: number;
  history: { year: number; score: number; rank: number }[];
  latest_rank: number | null;
  latest_score: number | null;
  data_label: string;
  risk?: Risk;
  baseline_rank?: number;
  history_rank_min?: number;
  history_rank_max?: number;
  rank_ratio?: number;
  volatility?: number;
  reasons?: string[];
  warnings?: string[];
  preference_matches?: number;
  // v2 成本与打分字段
  tuition_type?: string | null;
  accommodation?: number | null;
  duration_years?: number | null;
  major_category?: string | null;
  cost_year?: number | null;
  cost?: CostEstimate | null;
  school_score?: number | null;
  major_score?: number | null;
  rank_fit?: number | null;
  transfer_bonus?: number | null;
  total_score?: number | null;
  weights?: Weights | null;
  /** 官方真实投档核对；未收录（如演示账号浙江）为 null，属正常情况 */
  official?: OfficialCheck | null;
  /** RTM：体检相关提示（只提示、不过滤候选人；无体检数据时为 [] 或缺失） */
  physical_flags?: PhysicalFlag[];
  /** v3：招生计划年度对比（模拟样本，仅详情接口返回） */
  plan_trend?: { year: number; seats: number; change: number | null }[];
  plan_trend_label?: string;
}
/** 一条体检提示：level 只决定黄/红提示色，不构成报考资格认定，更不代表录取概率 */
export interface PhysicalFlag {
  level: "red" | "yellow";
  label: string;
  text: string;
}
/** 方案批次（RTM）：本科批 / 专科批 */
export type PlanBatch = "本科批" | "专科批";
/** 志愿表导入：逐行校验结果与报告 */
export interface PlanImportRowError {
  line: number;
  school?: string;
  group?: string;
  risk_label?: string;
  note?: string;
  reason: string;
}
export interface PlanImportReport {
  total: number;
  imported: number;
  rejected: number;
  errors: PlanImportRowError[];
}
export interface PlanImportResult {
  plan: Plan;
  report: PlanImportReport;
}
/** 方案状态（RTM）：草稿可编辑；已提交需先撤回才能编辑 */
export type PlanStatus = "draft" | "submitted";
export interface Plan {
  id: number;
  name: string;
  items: Group[];
  profile_snapshot: Profile;
  created_at: string;
  updated_at: string;
  /** RTM 批次与生命周期字段；旧版本后端缺失时按 本科批 / draft 处理 */
  batch?: PlanBatch | null;
  status?: PlanStatus | null;
  submitted_at?: string | null;
  idempotency_key?: string | null;
}
/** 一组候选的四年成本汇总（注意：/recommendations 的 total 是全部候选之和，不代表一份方案） */
export interface BudgetSummary {
  count: number;
  total: number;
  min: number;
  max: number;
  over_budget: number;
  budget?: number | null;
  usage?: number | null;
}
export interface Recommendation {
  items: Group[];
  counts: Record<Risk, number>;
  disclaimer: string;
  engine_version: string;
  mode?: PriorityMode;
  weights?: Weights;
  budget?: BudgetSummary;
  budget_cap?: number | null;
  ai_selection?: {
    model_label: string | null;
    skill: string;
    requested_count: number;
    selected_count: number;
    eligible_count: number;
    catalog_universities: number;
    catalog_groups: number;
    selected_universities: number;
    minimum_count: number;
    maximum_count: number;
    below_minimum: boolean;
    missing_tiers: Risk[];
    message: string;
  };
}
/** POST /recommendations/generate：按模式生成的冲稳保方案（1:2:1 配额） */
export interface GeneratedPlan extends Recommendation {
  missing_tiers: Risk[];
  message?: string;
}
export interface CompareSide {
  mode: PriorityMode;
  label: string;
  items: Group[];
  missing_tiers?: Risk[];
}
export interface CompareDiff {
  a_count: number;
  b_count: number;
  changed: number;
  added: number[];
  removed: number[];
  rank_delta: Record<string, number>;
  metric_delta: { school: number; major: number; rank_fit: number };
}
export interface RecommendationCompare {
  a: CompareSide;
  b: CompareSide;
  diff: CompareDiff;
  summary: string;
  weights: { a: Weights; b: Weights };
  disclaimer: string;
}
export interface Catalog {
  items: Group[];
  total: number;
  regions: string[];
  universities: CatalogUniversity[];
}
export interface CatalogUniversity extends University {
  group_ids: number[];
  group_count: number;
  location: {
    latitude: number;
    longitude: number;
    source_url: string;
    precision: string;
    label: string;
  } | null;
}
export interface MajorSummary {
  name: string;
  code: string;
  category: string;
  major_class: string;
  riasec_main: string[];
  as_of: string;
}
export interface MajorList {
  total: number;
  items: MajorSummary[];
  note?: string;
}
export interface MajorCard extends MajorSummary {
  study_what: string;
  fit_for: string;
  hard_where: string;
  career_where: string;
  riasec_secondary: string[];
  source: string;
  disclaimer: string;
}
export interface CoverageOption {
  subject: string;
  groups: number;
  gain: number;
}
export interface Coverage {
  chosen: string[];
  base_groups: number;
  options: CoverageOption[];
  disclaimer?: string;
}
export interface ReadinessBlocker {
  level: "red" | "yellow";
  label: string;
  condition: string;
  majors: string[];
  text: string;
  source?: string | null;
  source_url?: string | null;
}
export interface ReadinessTodo {
  type: string;
  window: string;
  source: string;
  source_url?: string | null;
  selected: boolean;
}
export interface Readiness {
  blockers: ReadinessBlocker[];
  warnings: ReadinessBlocker[];
  todos: ReadinessTodo[];
  version?: string;
  disclaimer: string;
  note?: string | null;
}
export interface BudgetEstimate {
  group_id: number;
  university: string;
  cost: CostEstimate;
  tier: string;
  budget_total?: number | null;
  over_budget: boolean;
  over_by: number;
  disclaimer: string;
}
export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}
export interface ChatReply {
  content: string;
  model: string;
  model_label: string;
  finish_reason: string;
  context?: ChatContextSummary | null;
}
export interface ChatContextSummary {
  profile_included: boolean;
  saved_plans_enabled: boolean;
  total_saved_plans: number;
  requested_plan_count: number;
  included_plan_count: number;
  omitted_plan_count: number;
  plan_names: string[];
  max_plans: number;
}
export interface ChatAvailableContext {
  profile_available: boolean;
  saved_plan_count: number;
  max_plans: number;
  options_truncated: boolean;
  plans: {
    id: number;
    name: string;
    group_count: number;
    updated_at: string;
  }[];
}

// ---------------------------------------------------------------- RTM：收藏 / 运营与数据质量
export interface FavoriteUniversity {
  id: number;
  name: string;
  city: string;
  region: string;
  level: string;
  level_tier: number | null;
  category: string;
}
/** GET /favorites：我的收藏（真实用户行为，按收藏时间倒序） */
export interface Favorite {
  id: number;
  university: FavoriteUniversity;
  created_at: string;
}
export interface FavoriteIds {
  ids: number[];
}
export interface FaqItem {
  id: number | string;
  category: string;
  question: string;
  answer: string;
  source: string | null;
  source_url: string | null;
}
/** GET /ops/faq：常见问题（支持 q / category 过滤） */
export interface FaqResult {
  total: number;
  categories: string[];
  items: FaqItem[];
}
export interface DictionaryMode {
  key: string;
  label: string;
  weights: Record<string, number>;
}
/** GET /ops/dictionary：数据字典（口径说明用） */
export interface DataDictionary {
  provinces: string[];
  subjects: string[];
  levels: string[];
  city_tiers: unknown;
  batches: string[];
  modes: DictionaryMode[];
  risks: Record<string, string>;
  budget_tiers: { name: string; range: string }[];
  data_sources: {
    id?: string;
    dataset?: string;
    province?: string;
    automation?: string;
  }[];
}
export interface SimulatedCounts {
  universities: number;
  groups: number;
  admissions: number;
  enrollments: number;
  major_cards: number;
}
export interface QualityVersion {
  dataset: string;
  province?: string | null;
  exam_year?: number | null;
  row_count?: number | null;
  published_at?: string | null;
  fetched_at?: string | null;
  source_url?: string | null;
  doc_status?: string | null;
  is_current?: boolean | null;
}
export interface PatrolItem {
  id?: string | number | null;
  dataset: string;
  ok: boolean | null;
  status: string | number | null;
  changed: boolean | null;
  checked_at: string | null;
}
export interface PatrolReport {
  last_checked_at: string | null;
  report_file?: string | null;
  items: PatrolItem[];
}
/** GET /ops/data-quality：数据质量看板（模拟数据量 + 真实数据覆盖 + 版本台账 + 巡检） */
export interface DataQuality {
  generated_at: string;
  simulated: SimulatedCounts;
  real: { total_rows: number; provinces: RealDataProvinceSummary[] };
  versions: QualityVersion[];
  patrol: PatrolReport | null;
  counts: {
    favorites: number;
    audit_logs: number;
    plans: number;
    faq: number;
  };
  disclaimer: string;
}
/** GET /ops/popularity：收藏热度（真实用户行为；空数据时 items 为空数组） */
export interface PopularityItem {
  university_id: number;
  name: string;
  city: string;
  region: string;
  level: string;
  level_tier: number | null;
  favorites: number;
}
export type PopularityResult =
  | PopularityItem[]
  | {
      total: number;
      items: PopularityItem[];
      note?: string | null;
    };
/** GET /ops/major-popularity：方案里专业出现次数（同一方案内去重） */
export interface MajorPopularityItem {
  name: string;
  count: number;
  category: string | null;
}
/** 后台专业目录维护（FR-M3-02） */
export interface AdminMajor {
  id: number;
  name: string;
  code: string | null;
  category: string;
  major_class: string | null;
  study_what: string;
  fit_for: string;
  hard_where: string;
  career_where: string;
  riasec_main: string[];
  riasec_secondary: string[];
  source: string;
  as_of: string;
  status: ContentStatus;
  version: number;
  updated_at: string | null;
}
export interface ProfileCompleteness {
  score: number;
  filled: string[];
  missing: string[];
}

// ---------------------------------------------------------------- M7：录取进程 / 模拟投档结果 / 征集志愿
export type ProcessState = "done" | "active" | "upcoming";
export interface ProcessEvent {
  stage: string;
  start: string | null;
  end: string | null;
  status: string | null;
  state: ProcessState;
}
export interface ProcessBatch {
  batch: string;
  events: ProcessEvent[];
  current_stage: string | null;
  next_window: string | null;
}
/** GET /process/schedule：分批次录取进程时间轴 */
export interface ProcessSchedule {
  province: string;
  batches: ProcessBatch[];
  note: string;
  updated_at: string;
}
export type AdmissionVerdict = "pass" | "fail" | "no_data";
export interface ProcessOfficial {
  exam_year: number;
  min_rank: number | null;
  min_score?: number | null;
  subject_type?: string | null;
  source_url?: string | null;
}
export interface ProcessResultItem {
  position: number;
  university: string;
  group_name: string;
  risk?: Risk | null;
  user_rank: number | null;
  official: ProcessOfficial | null;
  verdict: AdmissionVerdict;
  label: string;
}
/** GET /process/results/{plan_id}：按官方投档最低位次做的模拟投档判定（不代表录取结果） */
export interface ProcessResults {
  plan_id: number;
  plan_name: string;
  province: string;
  profile_rank: number | null;
  summary: { total: number; pass: number; fail: number; no_data: number };
  items: ProcessResultItem[];
  disclaimer: string;
}
export interface ProcessCollection {
  batch: string;
  start: string | null;
  end: string | null;
  days_left: number | null;
  status: string | null;
  note: string;
}

// ---------------------------------------------------------------- M8：政策资讯 / 消息中心 / 订阅
export interface NoticeItem {
  id: number | string;
  category: string;
  title: string;
  publish_date: string;
  source: string | null;
  source_url: string | null;
  summary: string;
  tags: string[];
}
/** GET /notices：政策资讯列表（分类 + 关键词筛选） */
export interface NoticeResult {
  total: number;
  categories: string[];
  items: NoticeItem[];
}
export interface MessageItem {
  id: number;
  type: string;
  title: string;
  body: string;
  link: string | null;
  created_at: string;
  read_at: string | null;
}
/** GET /messages：消息中心（unread 为当前未读数） */
export interface MessagesResult {
  unread: number;
  items: MessageItem[];
}
export interface MessageUnread {
  unread: number;
}
/** POST /messages/refresh：后端可能返回 created/added/new 等字段，前端兼容读取 */
export interface MessageRefreshResult {
  created?: number | null;
  added?: number | null;
  new?: number | null;
  new_count?: number | null;
  unread?: number | null;
  [key: string]: unknown;
}
/** GET/PUT /messages/subscription：提醒订阅设置 */
export interface MessageSubscription {
  types: string[];
  channel: string;
  lead_days: number;
}

/** GET /map/config：地图运行时配置（部署方自己的天地图 Key，换 Key 无需重新构建前端） */
export interface MapConfig {
  provider: string;
  configured: boolean;
  key: string;
  attribution: string;
  console_url: string;
}


/** GET /score-segment：一分一段位次参考（示例数据，非录取概率） */
export interface ScoreSegment {
  province: string;
  exam_year: number;
  subject_type: string;
  score: number;
  count: number;
  cumulative: number;
  rank_estimate: number;
  percentile: number;
  source_url: string;
  published_at: string;
  data_mode: string;
  note: string;
  disclaimer: string;
  total_candidates?: number;
}
export interface ScoreSegmentList {
  province: string;
  exam_year: number;
  subject_type: string;
  total: number;
  direction: string;
  segments: { score: number; count: number; cumulative: number }[];
  source_url: string;
  published_at: string;
  data_mode: string;
  note: string;
  disclaimer: string;
}


/** GET /ops/*：运营看板（仅管理员；数据来自审计日志与已保存方案） */
export interface OpsBehaviorDay {
  date: string;
  register: number;
  plan_create: number;
  plan_submit: number;
  result_query: number;
  favorite_add: number;
}
export interface OpsBehaviorTotals {
  register: number;
  plan_create: number;
  plan_submit: number;
  result_query: number;
  favorite_add: number;
}
export interface OpsBehavior {
  days: number;
  series: OpsBehaviorDay[];
  totals: OpsBehaviorTotals;
  note: string;
}
export interface OpsTierDistribution {
  total_plans: number;
  tiers: { reach: number; steady: number; safe: number };
  by_batch: { batch: string; reach: number; steady: number; safe: number }[];
  note: string;
}
export interface OpsReport {
  generated_at: string;
  period_days: number;
  users: { total: number; new_in_period: number };
  plans: { total: number; submitted: number; new_in_period: number };
  favorites: { total: number };
  messages: { total: number; unread: number };
  tiers: { reach: number; steady: number; safe: number };
  behavior_totals: OpsBehaviorTotals;
  quality: Record<string, unknown>;
  note: string;
}


/** 批次与填报时间配置（M10-01）：GET /batches 所有登录用户可读，PUT /ops/batches 仅管理员 */
export interface BatchConfig {
  name: string;
  active: boolean;
  sort_order: number;
  fill_start: string | null;
  fill_end: string | null;
  note: string | null;
  updated_at?: string | null;
}
export interface BatchConfigList {
  items: BatchConfig[];
  note: string;
}

// ---------------------------------------------------------------- M11：留学规划（官方入口索引）
export type StudyAbroadLanguageStatus = "reached" | "below" | "unknown";
/** 学校语言参考要求（雅思 / 托福，可能缺项） */
export interface StudyAbroadLanguage {
  ielts?: number | null;
  toefl?: number | null;
}
/** 留学升学路径：gaokao / post_gaokao / international（由后端 options.meta.pathways 提供） */
export interface StudyAbroadPathway {
  code: string;
  label: string;
  summary: string;
  note: string;
}
/** 某地区在某条升学路径下的申请说明 */
export interface StudyAbroadPathwayPlan extends StudyAbroadPathway {
  region_note: string;
}
/** 高考成绩是否被接受：true 接受 / false 通常不接受 / null 未标注（仅参考，以官网为准） */
export interface StudyAbroadGaokaoCheck {
  accepted: boolean | null;
  label: string;
  note: string;
}
export interface StudyAbroadRegionGaokao {
  accepted: boolean;
  note: string;
}
export interface StudyAbroadTest {
  code: string;
  label: string;
  scale: string;
  official_url: string;
  registration_url: string;
  note: string;
}
export interface StudyAbroadSchool {
  id: string;
  name: string;
  name_zh: string;
  official_url: string;
  language: StudyAbroadLanguage;
  majors: string[];
  intakes: string[];
  note: string;
  /** 该校是否接受高考成绩（仅参考）；旧数据可能缺省 */
  gaokao?: StudyAbroadGaokaoCheck;
  /** 常见申请资格 / 课程体系（A-Level、IB、SAT/AP 等） */
  qualifications?: string[];
}
export interface StudyAbroadRegion {
  code: string;
  label: string;
  application_portal: string;
  portal_url: string;
  note: string;
  schools: StudyAbroadSchool[];
  /** 该地区在各升学路径下的申请说明，key 为 pathway code */
  pathways?: Record<string, string>;
  gaokao?: StudyAbroadRegionGaokao;
}
export interface StudyAbroadMeta {
  purpose?: string;
  updated_at?: string;
  data_mode?: string;
  note?: string;
  language_hint?: string;
  /** 升学路径定义（表单下拉与结果卡使用） */
  pathways?: StudyAbroadPathway[];
  [key: string]: unknown;
}
/** GET /study-abroad/options：考试、地区与院校索引（只做官方入口索引） */
export interface StudyAbroadOptions {
  meta: StudyAbroadMeta;
  tests: StudyAbroadTest[];
  regions: StudyAbroadRegion[];
  disclaimer: string;
}
export interface StudyAbroadTarget {
  region: string;
  region_label: string;
  school_id: string;
  school_name: string;
  school_name_zh: string;
  test_type: string;
  test_label: string;
  test_score: number;
  target_major: string | null;
  /** 升学路径 code：gaokao / post_gaokao / international */
  path: string;
  path_label: string;
  /** 高考成绩（仅 gaokao 路径填写，用于结果提示） */
  gaokao_score: number | null;
  saved_at: string;
}
export interface StudyAbroadTargetPayload {
  region: string;
  school_id: string;
  test_type: string;
  test_score: number;
  target_major?: string | null;
  /** 升学路径（必传，默认 gaokao） */
  path: string;
  gaokao_score?: number | null;
}
export interface StudyAbroadPlanSchool {
  id: string;
  name: string;
  name_zh: string;
  official_url: string;
  language?: StudyAbroadLanguage;
  majors?: string[];
  intakes?: string[];
  note?: string;
  gaokao?: StudyAbroadGaokaoCheck;
  qualifications?: string[];
}
/** 语言要求三态对比：达到 / 低于 / 暂无参考（不是录取概率） */
export interface StudyAbroadLanguageCheck {
  test_type: string;
  test_label: string;
  scale: string;
  user_score: number;
  required: number | null;
  status: StudyAbroadLanguageStatus;
  label: string;
}
export interface StudyAbroadLink {
  label: string;
  url: string;
}
export interface StudyAbroadChecklistItem {
  key: string;
  label: string;
  detail: string;
}
export interface StudyAbroadTimelineItem {
  stage: string;
  when: string;
  detail: string;
}
export interface StudyAbroadPlan {
  school: StudyAbroadPlanSchool;
  language: StudyAbroadLanguageCheck;
  /** 当前升学路径的说明与该地区申请建议 */
  pathway: StudyAbroadPathwayPlan;
  /** 高考成绩认可参考（仅 gaokao 路径重点展示） */
  gaokao: StudyAbroadGaokaoCheck;
  /** 路径相关提醒（如需要预科 / 材料差异），非空时醒目展示 */
  path_warning?: string | null;
  links: StudyAbroadLink[];
  checklist: StudyAbroadChecklistItem[];
  timeline: StudyAbroadTimelineItem[];
}
/** GET /study-abroad/target：当前留学目标与结果（未保存时 target/plan 为 null） */
export interface StudyAbroadState {
  target: StudyAbroadTarget | null;
  plan: StudyAbroadPlan | null;
  disclaimer: string;
}

// ---------------------------------------------------------------- v3 管理员：数据版本审核 / 系统配置 / 权限审计
export type DataVersionReviewStatus = "pending" | "approved" | "rejected";
export interface DataVersionItem {
  id: number;
  dataset: string;
  province: string | null;
  exam_year: number | null;
  source_url: string;
  published_at: string | null;
  fetched_at: string;
  parser_version: string;
  doc_status: string;
  row_count: number | null;
  is_current: boolean;
  review_status: DataVersionReviewStatus;
  review_status_label: string;
  reviewed_by: string | null;
  reviewed_at: string | null;
  review_note: string | null;
  content_sha256: string;
  note: string | null;
  created_at: string | null;
}
export interface DataVersionList {
  total: number;
  counts: Record<DataVersionReviewStatus, number>;
  current: number;
  items: DataVersionItem[];
  note: string;
}
export interface SystemConfig {
  app: {
    name: string;
    version: string;
    python: string;
    env_file: boolean;
  };
  database: {
    backend: string;
    host?: string;
    database?: string;
    location?: string;
    secure: boolean;
  };
  security: {
    jwt_expire_minutes: number;
    cors_origins: string[];
    demo_account: boolean;
    admin_emails: string[];
    admin_count: number;
  };
  ai: {
    provider: string;
    base_url_host: string;
    model: string;
    model_label: string;
    key_configured: boolean;
    keyless_channel: boolean;
    ready: boolean;
    timeout_seconds: number;
  };
  map: {
    provider: string;
    tianditu_key_configured: boolean;
  };
  note: string;
}
export interface PermissionAudit {
  users: { total: number; admins: number; candidates: number };
  admins: { email: string; name: string }[];
  recent_logins: { email: string; at: string | null }[];
  admin_actions: {
    action: string;
    target: string | null;
    email: string;
    at: string | null;
  }[];
  denied_count: number;
  note: string;
}
export interface UniversityOption {
  id: number;
  name: string;
  city: string;
  region: string;
}
export type ApplicationStatus = "pending" | "approved" | "rejected";
export interface UniversityApplication {
  id: number;
  user_id: number;
  applicant_email: string | null;
  applicant_name: string | null;
  university_id: number;
  university_name: string;
  university_status: string | null;
  license_no: string;
  contact_name: string;
  contact_phone: string;
  status: ApplicationStatus;
  remark: string | null;
  reviewer_email: string | null;
  reviewed_at: string | null;
  created_at: string | null;
}
export interface UniversityApplicationList {
  items: UniversityApplication[];
  total: number;
  limit?: number;
  offset?: number;
}
export type UniversityStatus = "published" | "offline";
export interface AdminUniversity {
  id: number;
  name: string;
  city: string;
  region: string;
  level: string;
  category: string;
  description: string;
  initials: string;
  color: string;
  official_url: string | null;
  status: UniversityStatus;
  owner_user_id: number | null;
  owner_email: string | null;
  groups: number;
}
export interface AdminUniversityList {
  items: AdminUniversity[];
  limit?: number;
  offset?: number;
}
export interface ScoreImportBatch {
  id: number;
  filename: string;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  status: "previewed" | "committed";
  created_at: string | null;
  committed_at: string | null;
}
export interface ScoreImportRow {
  row_no: number;
  data: Record<string, unknown>;
  status: "valid" | "invalid";
  errors: { field: string; message: string }[];
}
export interface ScoreImportPreview {
  batch: ScoreImportBatch;
  rows: ScoreImportRow[];
}
export type ProfileReviewType = "bonus" | "special";
export type ProfileReviewStatus = "pending" | "approved" | "rejected";
export interface ProfileReview {
  id: number;
  user_id: number;
  applicant_email: string | null;
  applicant_name: string | null;
  type: ProfileReviewType;
  payload: Record<string, unknown>;
  status: ProfileReviewStatus;
  remark: string | null;
  reviewer_email: string | null;
  reviewed_at: string | null;
  created_at: string | null;
}
export type ContentStatus = "draft" | "published" | "offline";
export interface AdminAnnouncement {
  id: number;
  category: string;
  title: string;
  summary: string;
  source: string | null;
  source_url: string | null;
  tags: string[];
  publish_date: string;
  status: ContentStatus;
  author_email: string | null;
  published_at: string | null;
  created_at: string | null;
  updated_at: string | null;
}
export interface AdminCharter {
  id: number;
  university_id: number;
  university_name: string | null;
  year: number;
  title: string;
  content: string | null;
  attachment_url: string | null;
  status: ContentStatus;
  author_email: string | null;
  published_at: string | null;
  created_at: string | null;
  updated_at: string | null;
}
