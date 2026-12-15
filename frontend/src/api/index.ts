import { http } from "./http";
import type {
  User,
  Profile,
  Plan,
  Recommendation,
  RecommendationCompare,
  GeneratedPlan,
  PriorityMode,
  Catalog,
  Group,
  MajorList,
  MajorCard,
  Coverage,
  Readiness,
  BudgetEstimate,
  ChatMessage,
  ChatReply,
  ChatAvailableContext,
  ChatContextSummary,
  RealDataSummary,
  RealDataRows,
  RealDataSchool,
  PlanBatch,
  Favorite,
  FavoriteIds,
  FaqResult,
  DataDictionary,
  DataQuality,
  PopularityResult,
  MajorPopularityItem,
  AdminMajor,
  ProfileCompleteness,
  ProcessSchedule,
  ProcessResults,
  ProcessCollection,
  NoticeItem,
  NoticeResult,
  MessagesResult,
  MessageUnread,
  MessageRefreshResult,
  MessageSubscription,
  MapConfig,
  PlanImportResult,
  ScoreSegment,
  ScoreSegmentList,
  OpsBehavior,
  OpsTierDistribution,
  OpsReport,
  BatchConfig,
  BatchConfigList,
  StudyAbroadOptions,
  StudyAbroadState,
  StudyAbroadTargetPayload,
  DataVersionList,
  DataVersionItem,
  SystemConfig,
  PermissionAudit,
  UniversityOption,
  UniversityApplication,
  UniversityApplicationList,
  AdminUniversity,
  AdminUniversityList,
  ScoreImportBatch,
  ScoreImportPreview,
  ProfileReview,
  AdminAnnouncement,
  AdminCharter,
} from "./types";
export const api = {
  chatConfig: () =>
    http.get<{ configured: boolean; model_label: string }>("/chat/config"),
  /** 地图运行时配置：Key 由后端 .env 提供，部署方换 Key 不必重新构建前端 */
  mapConfig: () => http.get<MapConfig>("/map/config"),
  chatContext: () => http.get<ChatAvailableContext>("/chat/context"),
  chat: (
    messages: ChatMessage[],
    options: {
      use_profile: boolean;
      use_saved_plans: boolean;
      plan_ids: number[] | null;
    },
    signal: AbortSignal,
  ) =>
    http.post<ChatReply>(
      "/chat",
      { messages, ...options },
      { timeout: 135000, signal },
    ),
  login: (data: { email: string; password: string }) =>
    http.post<{ access_token: string; user: User }>("/auth/login", data),
  register: (data: { email: string; password: string; name: string }) =>
    http.post<{ access_token: string; user: User }>("/auth/register", data),
  me: () => http.get<User>("/auth/me"),
  logout: () => http.post("/auth/logout"),
  profile: (data: Profile) => http.put<User>("/auth/profile", data),
  name: (name: string) => http.patch<User>("/auth/me", { name }),
  password: (data: { current_password: string; new_password: string }) =>
    http.put("/auth/password", data),
  /** v2：mode = 取舍沙盘的排序模式；budget_cap 为显式预算硬筛（默认不隐藏候选） */
  recommendations: (options: { mode?: PriorityMode; budget_cap?: number } = {}) =>
    http.get<Recommendation>("/recommendations", {
      params: {
        ...(options.mode ? { mode: options.mode } : {}),
        ...(options.budget_cap ? { budget_cap: options.budget_cap } : {}),
      },
    }),
  /** v2：同一候选池、同一配额下两种模式的并排差异 */
  compare: (
    mode_a: PriorityMode,
    mode_b: PriorityMode,
    count = 12,
  ) =>
    http.get<RecommendationCompare>("/recommendations/compare", {
      params: { mode_a, mode_b, count },
    }),
  /** v2：按当前模式生成冲稳保方案（1:2:1 配额） */
  generatePlan: (count = 12, mode?: PriorityMode) =>
    http.post<GeneratedPlan>("/recommendations/generate", null, {
      params: { count, ...(mode ? { mode } : {}) },
    }),
  aiMatch: (count: number, signal: AbortSignal) =>
    http.post<Recommendation>(
      "/recommendations/ai",
      { count },
      { timeout: 135000, signal },
    ),
  majors: () => http.get<MajorList>("/majors"),
  majorDetail: (name: string) =>
    http.get<MajorCard>(`/majors/${encodeURIComponent(name)}`),
  coverage: () => http.get<Coverage>("/options/coverage"),
  readiness: (groupId: number) => http.get<Readiness>(`/groups/${groupId}/readiness`),
  budgetEstimate: (groupId: number) =>
    http.get<BudgetEstimate>("/budget/estimate", { params: { group_id: groupId } }),
  meta: () =>
    http.get<{
      regions: string[];
      modes: { key: PriorityMode; label: string; weights: Record<string, number> }[];
      budget_tiers: { name: string; range: string }[];
      engine_version: string;
      disclaimer: string;
    }>("/meta"),
  catalog: (params: Record<string, unknown>) =>
    http.get<Catalog>("/catalog", { params }),
  catalogDetail: (id: number, params: Record<string, unknown>) =>
    http.get<Group>(`/catalog/${id}`, { params }),
  /** 官方真实投档数据：覆盖省份、行数、公告发布时间与来源（需登录） */
  realDataSummary: () => http.get<RealDataSummary>("/real-data/summary"),
  /**
   * 官方真实投档明细（服务端分页，单省 14 万条量级，勿全量拉取）。
   * province 仅支持 辽宁 / 贵州 / 黑龙江；其他省份后端返回 422（该省官方数据尚未收录）。
   */
  realDataRows: (params: {
    province: string;
    year?: number | null;
    q?: string;
    page?: number;
    page_size?: number;
  }) => http.get<RealDataRows>("/real-data/rows", { params }),
  /** 单校官方投档核对（最近一年 + 近 20 条记录） */
  realDataSchool: (name: string, province: string) =>
    http.get<RealDataSchool>("/real-data/school", {
      params: { name, province },
    }),
  overview: () =>
    http.get<{
      universities: number;
      groups: number;
      plans: number;
      data_label: string;
    }>("/overview"),
  /** 批次与填报时间配置（M10-01）：所有登录用户可读 */
  batches: () => http.get<BatchConfigList>("/batches"),
  /** 管理员保存批次配置（M10-01） */
  saveBatches: (batches: BatchConfig[]) =>
    http.put<BatchConfigList>("/ops/batches", { batches }),
  /** 运营看板（仅管理员，M9-01/03/05） */
  opsBehavior: (days = 30) =>
    http.get<OpsBehavior>("/ops/behavior", { params: { days } }),
  opsTierDistribution: () =>
    http.get<OpsTierDistribution>("/ops/tier-distribution"),
  opsReport: (days = 30) =>
    http.get<OpsReport>("/ops/report", { params: { days } }),
  opsReportExport: (days = 30) =>
    http.get<Blob>("/ops/report/export", { params: { days }, responseType: "blob" }),
  /** v3（M3-05）：数据版本台账与审核发布（仅管理员） */
  dataVersions: (status?: string) =>
    http.get<DataVersionList>("/ops/data-versions", {
      params: status ? { status } : {},
    }),
  reviewDataVersion: (id: number, decision: "approved" | "rejected", note?: string) =>
    http.post<DataVersionItem>(`/ops/data-versions/${id}/review`, {
      decision,
      note: note || null,
    }),
  /** v3（M10-05）：系统参数与接口配置（只读，仅管理员） */
  systemConfig: () => http.get<SystemConfig>("/ops/system-config"),
  /** v3（M10-03）：权限审计（仅管理员，邮箱已脱敏） */
  permissionAudit: () => http.get<PermissionAudit>("/ops/permissions"),
  /** 一分一段（M4-02）：分数 → 位次参考；示例数据，不代表录取结果 */
  scoreSegment: (province: string, year: number, score: number) =>
    http.get<ScoreSegment>("/score-segment", { params: { province, year, score } }),
  /** 一分一段分段列表（分数降序） */
  scoreSegments: (province: string, year: number, limit = 60) =>
    http.get<ScoreSegmentList>("/score-segment/segments", { params: { province, year, limit } }),
  plans: () => http.get<Plan[]>("/plans"),
  /** 志愿表 CSV 导入：返回草案方案 + 逐行校验报告（可部分成功） */
  importPlan: (content: string, options: { name?: string; batch?: PlanBatch } = {}) =>
    http.post<PlanImportResult>("/plans/import", { content, ...options }),
  planTemplate: () =>
    http.get<Blob>("/plans/import/template", { responseType: "blob" }),
  /** 保存 / 更新方案；RTM 新增 batch（'本科批'|'专科批'），仅草稿可编辑 */
  savePlan: (
    name: string,
    group_ids: number[],
    id?: number,
    batch: PlanBatch = "本科批",
  ) =>
    id
      ? http.put<Plan>(`/plans/${id}`, { name, group_ids, batch })
      : http.post<Plan>("/plans", { name, group_ids, batch }),
  deletePlan: (id: number) => http.delete(`/plans/${id}`),
  exportPlan: (id: number) =>
    http.get<Blob>(`/plans/${id}/export`, { responseType: "blob" }),
  /**
   * 提交方案（RTM）。Idempotency-Key 由前端生成：同一草稿重试复用同一个 key，
   * 提交成功后清空；后端按 key 幂等，避免重复提交产生多份记录。
   */
  submitPlan: (id: number, idempotencyKey: string) =>
    http.post<Plan>(`/plans/${id}/submit`, null, {
      headers: { "Idempotency-Key": idempotencyKey },
    }),
  /** 撤回到草稿（RTM）：仅已提交方案可撤回 */
  withdrawPlan: (id: number) => http.post<Plan>(`/plans/${id}/withdraw`),
  // ---------------------------------------------------------------- RTM：收藏
  favorites: () => http.get<Favorite[]>("/favorites"),
  favoriteIds: () => http.get<FavoriteIds>("/favorites/ids"),
  addFavorite: (university_id: number) =>
    http.post<Favorite>("/favorites", { university_id }),
  removeFavorite: (university_id: number) =>
    http.delete(`/favorites/${university_id}`),
  // ---------------------------------------------------------------- RTM：运营 / 数据质量
  faq: (params: { q?: string; category?: string } = {}) =>
    http.get<FaqResult>("/ops/faq", { params }),
  dictionary: () => http.get<DataDictionary>("/ops/dictionary"),
  dataQuality: () => http.get<DataQuality>("/ops/data-quality"),
  popularity: (limit = 10) =>
    http.get<PopularityResult>("/ops/popularity", { params: { limit } }),
  majorPopularity: (limit = 10) =>
    http.get<MajorPopularityItem[]>("/ops/major-popularity", { params: { limit } }),
  profileCompleteness: () =>
    http.get<ProfileCompleteness>("/ops/profile-completeness"),
  // ---------------------------------------------------------------- M7：录取进程 / 模拟投档 / 征集
  /** 分批次录取进程时间轴（done/active/upcoming） */
  processSchedule: (province: string) =>
    http.get<ProcessSchedule>("/process/schedule", { params: { province } }),
  /** 按方案逐条比对官方投档最低位次，生成模拟投档判定（不代表录取结果） */
  processResults: (planId: number) =>
    http.get<ProcessResults>(`/process/results/${planId}`),
  processResultsExport: (planId: number) =>
    http.get<Blob>(`/process/results/${planId}/export`, {
      responseType: "blob",
    }),
  /** 征集志愿时间窗口与剩余天数 */
  processCollection: (province: string) =>
    http.get<ProcessCollection>("/process/collection", {
      params: { province },
    }),
  // ---------------------------------------------------------------- M8：政策资讯 / 消息 / 订阅
  notices: (params: { category?: string; q?: string; limit?: number } = {}) =>
    http.get<NoticeResult>("/notices", { params }),
  notice: (id: number | string) => http.get<NoticeItem>(`/notices/${id}`),
  messages: (onlyUnread = false) =>
    http.get<MessagesResult>("/messages", {
      params: { only_unread: onlyUnread },
    }),
  unreadCount: () => http.get<MessageUnread>("/messages/unread-count"),
  readMessage: (id: number) => http.post(`/messages/${id}/read`),
  readAllMessages: () => http.post("/messages/read-all"),
  /** 触发后端重新检查并生成提醒；返回新增条数等字段 */
  refreshMessages: () => http.post<MessageRefreshResult>("/messages/refresh"),
  messageSubscription: () =>
    http.get<MessageSubscription>("/messages/subscription"),
  saveMessageSubscription: (data: MessageSubscription) =>
    http.put<MessageSubscription>("/messages/subscription", data),
  // ---------------------------------------------------------------- M11：留学规划
  /** 留学规划选项：考试类型、目标地区与院校索引（本模块只做官方入口索引，不代填申请表） */
  studyAbroadOptions: () =>
    http.get<StudyAbroadOptions>("/study-abroad/options"),
  /** 当前留学目标：target 为已保存目标，plan 为语言要求对比 / 清单 / 时间线 */
  studyAbroadTarget: () => http.get<StudyAbroadState>("/study-abroad/target"),
  /** 保存留学目标（按用户 upsert，返回最新 target/plan） */
  saveStudyAbroadTarget: (payload: StudyAbroadTargetPayload) =>
    http.put<StudyAbroadState>("/study-abroad/target", payload),
  /** 清除留学目标（204） */
  clearStudyAbroadTarget: () => http.delete("/study-abroad/target"),
  // ---------------------------------------------------------------- D2：院校账号 / 院校库
  universityOptions: () =>
    http.get<{ items: UniversityOption[] }>("/universities/options"),
  myUniversityApplications: () =>
    http.get<UniversityApplicationList>("/university-applications/mine"),
  applyUniversity: (data: {
    university_id: number;
    license_no: string;
    contact_name: string;
    contact_phone: string;
    remark?: string | null;
  }) => http.post<UniversityApplication>("/university-applications", data),
  opsUniversityApplications: (params: { status?: string; limit?: number; offset?: number } = {}) =>
    http.get<UniversityApplicationList>("/ops/university-applications", { params }),
  reviewUniversityApplication: (
    id: number,
    data: { decision: "approved" | "rejected"; note?: string | null },
  ) =>
    http.post<UniversityApplication>(
      `/ops/university-applications/${id}/review`,
      data,
    ),
  opsUniversities: (params: { q?: string; status?: string; limit?: number; offset?: number } = {}) =>
    http.get<AdminUniversityList>("/ops/universities", { params }),
  createUniversity: (data: {
    name: string;
    city: string;
    region: string;
    level?: string;
    category?: string;
    description?: string;
    official_url?: string | null;
    status?: "published" | "offline";
  }) => http.post<AdminUniversity>("/ops/universities", data),
  updateUniversity: (id: number, data: Record<string, unknown>) =>
    http.put<AdminUniversity>(`/ops/universities/${id}`, data),
  universityProfile: () => http.get<AdminUniversity>("/university/profile"),
  updateUniversityProfile: (data: { description?: string; official_url?: string | null }) =>
    http.put<AdminUniversity>("/university/profile", data),
  // ---------------------------------------------------------------- D3：成绩导入 / 加分专项
  importTemplate: () =>
    http.get<Blob>("/profile/import/template", { responseType: "blob" }),
  previewImport: (filename: string, content: string) =>
    http.post<ScoreImportPreview>("/profile/import/preview", { filename, content }),
  commitImport: (batchId: number, rowNo?: number) =>
    http.post<{ batch: ScoreImportBatch; row_no: number; profile: unknown }>(
      "/profile/import/commit",
      { batch_id: batchId, row_no: rowNo ?? null },
    ),
  importBatches: () =>
    http.get<{ items: ScoreImportBatch[] }>("/profile/import/batches"),
  submitProfileReview: (data: {
    type: "bonus" | "special";
    bonus_points?: number;
    bonus_type?: string;
    special_programs?: string[];
  }) => http.post<ProfileReview>("/profile/reviews", data),
  myProfileReviews: () =>
    http.get<{ items: ProfileReview[] }>("/profile/reviews/mine"),
  opsProfileReviews: (params: { status?: string; limit?: number; offset?: number } = {}) =>
    http.get<{ items: ProfileReview[] }>("/ops/profile-reviews", { params }),
  reviewProfileReview: (
    id: number,
    data: { decision: "approved" | "rejected"; note?: string | null },
  ) => http.post<ProfileReview>(`/ops/profile-reviews/${id}/review`, data),
  // ---------------------------------------------------------------- D4：内容发布
  opsAnnouncements: (params: { status?: string; limit?: number; offset?: number } = {}) =>
    http.get<{ items: AdminAnnouncement[] }>("/ops/announcements", { params }),
  createAnnouncement: (data: Record<string, unknown>) =>
    http.post<AdminAnnouncement>("/ops/announcements", data),
  updateAnnouncement: (id: number, data: Record<string, unknown>) =>
    http.put<AdminAnnouncement>(`/ops/announcements/${id}`, data),
  opsCharters: (params: { university_id?: number; year?: number; status?: string } = {}) =>
    http.get<{ items: AdminCharter[] }>("/ops/charters", { params }),
  createCharter: (data: Record<string, unknown>) =>
    http.post<AdminCharter>("/ops/charters", data),
  updateCharter: (id: number, data: Record<string, unknown>) =>
    http.put<AdminCharter>(`/ops/charters/${id}`, data),
  // ---------------------------------------------------------------- D6：专业目录维护
  opsMajors: (params: { q?: string; status?: string; limit?: number; offset?: number } = {}) =>
    http.get<{ items: AdminMajor[]; total: number }>("/ops/majors", { params }),
  createMajor: (data: Record<string, unknown>) =>
    http.post<AdminMajor>("/ops/majors", data),
  updateMajor: (id: number, data: Record<string, unknown>) =>
    http.put<AdminMajor>(`/ops/majors/${id}`, data),
};

// ---------------------------------------------------------------- AI 问答流式（SSE）
export interface ChatStreamMeta {
  context: ChatContextSummary;
  model_label: string;
}
export interface ChatStreamResult {
  content: string;
  model: string;
  model_label: string;
  finish_reason: string;
  context: ChatContextSummary | null;
}

function parseSseBlock(block: string): { event: string; data: unknown } | null {
  let event = "message";
  let data = "";
  for (const line of block.split("\n")) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) data += line.slice(5).trim();
  }
  if (!data) return null;
  try {
    return { event, data: JSON.parse(data) };
  } catch {
    return null;
  }
}

/** 流式问答：逐段回调，返回与 /chat 相同语义的结果；首字到达即可渲染，降低等待感。 */
export async function chatStream(
  messages: ChatMessage[],
  options: { use_profile: boolean; use_saved_plans: boolean; plan_ids: number[] | null },
  signal: AbortSignal,
  onDelta: (delta: string) => void,
  onMeta?: (meta: ChatStreamMeta) => void,
): Promise<ChatStreamResult> {
  const token = localStorage.getItem("sunpath.token");
  const base = import.meta.env.VITE_API_BASE_URL || "/api";
  const response = await fetch(`${base}/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ messages, ...options }),
    signal,
  });
  if (!response.ok) {
    let detail: unknown;
    try {
      detail = (await response.json()).detail;
    } catch {
      /* 非 JSON 错误体 */
    }
    throw new Error(
      typeof detail === "string" ? detail : "发送失败，请稍后重试",
    );
  }
  if (!response.body) throw new Error("当前浏览器不支持流式响应");
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let content = "";
  let result: ChatStreamResult | null = null;
  let streamError: string | null = null;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let index: number;
    while ((index = buffer.indexOf("\n\n")) >= 0) {
      const parsed = parseSseBlock(buffer.slice(0, index));
      buffer = buffer.slice(index + 2);
      if (!parsed) continue;
      const payload = parsed.data as Record<string, unknown>;
      if (parsed.event === "meta") {
        onMeta?.({
          context: payload.context as ChatContextSummary,
          model_label: String(payload.model_label ?? ""),
        });
      } else if (parsed.event === "delta") {
        const delta = typeof payload.content === "string" ? payload.content : "";
        if (delta) {
          content += delta;
          onDelta(delta);
        }
      } else if (parsed.event === "done") {
        result = {
          content,
          model: String(payload.model ?? ""),
          model_label: String(payload.model_label ?? ""),
          finish_reason: String(payload.finish_reason ?? "stop"),
          context: (payload.context as ChatContextSummary) ?? null,
        };
      } else if (parsed.event === "error") {
        streamError =
          typeof payload.detail === "string"
            ? payload.detail
            : "模型服务暂时不可用，请稍后重试";
      }
    }
  }
  if (streamError) throw new Error(streamError);
  if (!result) throw new Error("回答中断，请重试");
  return result;
}
