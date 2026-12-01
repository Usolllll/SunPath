<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import {
  Building2,
  CheckCircle2,
  Clock3,
  RefreshCw,
  ShieldCheck,
  XCircle,
} from "lucide-vue-next";
import { ElMessage } from "element-plus/es/components/message/index";
import { api } from "../api";
import type {
  AdminUniversity,
  UniversityApplication,
  UniversityOption,
} from "../api/types";
import { useAuth } from "../stores/auth";

const auth = useAuth();
const isOps = computed(() => auth.hasRole("operator", "admin"));
const isUniversity = computed(
  () => auth.hasRole("university") && !isOps.value,
);
const isCandidate = computed(() => !isOps.value && !isUniversity.value);

const loading = ref(false);
const options = ref<UniversityOption[]>([]);
const myApplications = ref<UniversityApplication[]>([]);
const applications = ref<UniversityApplication[]>([]);
const universities = ref<AdminUniversity[]>([]);
const selfUniversity = ref<AdminUniversity | null>(null);

const applyForm = reactive({
  university_id: undefined as number | undefined,
  license_no: "",
  contact_name: "",
  contact_phone: "",
  remark: "",
});
const selfForm = reactive({
  description: "",
  official_url: "",
});

const reviewDialog = reactive({
  visible: false,
  application: null as UniversityApplication | null,
  decision: "approved" as "approved" | "rejected",
  note: "",
  busy: false,
});

const universityDialog = reactive({
  visible: false,
  mode: "create" as "create" | "edit",
  busy: false,
  form: {
    id: 0,
    name: "",
    city: "",
    region: "浙江",
    level: "其他",
    category: "综合类",
    description: "",
    official_url: "",
    status: "published" as "published" | "offline",
  },
});

const statusMap: Record<string, { text: string; type: "warning" | "success" | "danger" }> = {
  pending: { text: "待审核", type: "warning" },
  approved: { text: "已通过", type: "success" },
  rejected: { text: "已驳回", type: "danger" },
};

function statusText(status: string) {
  return statusMap[status]?.text ?? status;
}
function statusType(status: string) {
  return statusMap[status]?.type ?? "warning";
}
function timeText(value: string | null) {
  if (!value) return "—";
  return value.replace("T", " ").slice(0, 16);
}

async function load() {
  loading.value = true;
  try {
    if (isOps.value) {
      const [apps, unis] = await Promise.all([
        api.opsUniversityApplications({ limit: 100 }),
        api.opsUniversities({ limit: 100 }),
      ]);
      applications.value = apps.data.items;
      universities.value = unis.data.items;
    } else if (isUniversity.value) {
      const profile = await api.universityProfile();
      selfUniversity.value = profile.data;
      selfForm.description = profile.data.description;
      selfForm.official_url = profile.data.official_url ?? "";
    } else {
      const [optionResponse, mine] = await Promise.all([
        api.universityOptions(),
        api.myUniversityApplications(),
      ]);
      options.value = optionResponse.data.items;
      myApplications.value = mine.data.items;
    }
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "院校信息加载失败");
  } finally {
    loading.value = false;
  }
}

async function submitApplication() {
  if (!applyForm.university_id) {
    ElMessage.warning("请选择要申请的院校");
    return;
  }
  if (!applyForm.license_no.trim() || !applyForm.contact_name.trim() || !applyForm.contact_phone.trim()) {
    ElMessage.warning("资质编号、联系人和电话都要填");
    return;
  }
  try {
    await api.applyUniversity({
      university_id: applyForm.university_id,
      license_no: applyForm.license_no.trim(),
      contact_name: applyForm.contact_name.trim(),
      contact_phone: applyForm.contact_phone.trim(),
      remark: applyForm.remark.trim() || null,
    });
    ElMessage.success("申请已提交，等待运营审核");
    applyForm.license_no = "";
    applyForm.remark = "";
    await load();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "提交失败");
  }
}

function openReview(application: UniversityApplication, decision: "approved" | "rejected") {
  reviewDialog.application = application;
  reviewDialog.decision = decision;
  reviewDialog.note = "";
  reviewDialog.visible = true;
}

async function confirmReview() {
  if (!reviewDialog.application) return;
  reviewDialog.busy = true;
  try {
    await api.reviewUniversityApplication(reviewDialog.application.id, {
      decision: reviewDialog.decision,
      note: reviewDialog.note.trim() || null,
    });
    ElMessage.success(reviewDialog.decision === "approved" ? "已通过并绑定院校账号" : "已驳回");
    reviewDialog.visible = false;
    await load();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "审核失败");
  } finally {
    reviewDialog.busy = false;
  }
}

async function saveSelf() {
  try {
    const updated = await api.updateUniversityProfile({
      description: selfForm.description,
      official_url: selfForm.official_url.trim() || null,
    });
    selfUniversity.value = updated.data;
    ElMessage.success("本校资料已保存");
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "保存失败");
  }
}

function openCreate() {
  universityDialog.mode = "create";
  universityDialog.form = {
    id: 0,
    name: "",
    city: "",
    region: "浙江",
    level: "其他",
    category: "综合类",
    description: "",
    official_url: "",
    status: "published",
  };
  universityDialog.visible = true;
}

function openEdit(row: AdminUniversity) {
  universityDialog.mode = "edit";
  universityDialog.form = {
    id: row.id,
    name: row.name,
    city: row.city,
    region: row.region,
    level: row.level,
    category: row.category,
    description: row.description,
    official_url: row.official_url ?? "",
    status: row.status,
  };
  universityDialog.visible = true;
}

async function saveUniversity() {
  if (!universityDialog.form.name.trim() || !universityDialog.form.city.trim()) {
    ElMessage.warning("院校名称和城市不能为空");
    return;
  }
  universityDialog.busy = true;
  try {
    if (universityDialog.mode === "create") {
      await api.createUniversity({
        name: universityDialog.form.name.trim(),
        city: universityDialog.form.city.trim(),
        region: universityDialog.form.region,
        level: universityDialog.form.level,
        category: universityDialog.form.category,
        description: universityDialog.form.description,
        official_url: universityDialog.form.official_url.trim() || null,
        status: universityDialog.form.status,
      });
      ElMessage.success("院校已新增");
    } else {
      await api.updateUniversity(universityDialog.form.id, {
        name: universityDialog.form.name.trim(),
        city: universityDialog.form.city.trim(),
        region: universityDialog.form.region,
        level: universityDialog.form.level,
        category: universityDialog.form.category,
        description: universityDialog.form.description,
        official_url: universityDialog.form.official_url.trim() || null,
        status: universityDialog.form.status,
      });
      ElMessage.success("院校资料已更新");
    }
    universityDialog.visible = false;
    await load();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "保存失败");
  } finally {
    universityDialog.busy = false;
  }
}

onMounted(load);
</script>

<template>
  <div class="page-heading">
    <div>
      <div class="eyebrow">SCHOOL ACCOUNT &amp; CATALOG</div>
      <h1>{{ isOps ? "院校库与账号审核" : isUniversity ? "本校资料维护" : "院校招生账号申请" }}</h1>
      <p>
        {{
          isOps
            ? "审核院校招生账号、维护院校库；院校名称、归属与上下架状态都会写审计。"
            : isUniversity
              ? "这里只能修改本校的公开介绍和招生入口，名称、归属与上下架由运营维护。"
              : "用院校官方资质申请招生账号；审核通过后账号会绑定到该院校，只能维护本校信息。"
        }}
      </p>
    </div>
    <div class="heading-actions">
      <el-button :loading="loading" @click="load"><RefreshCw :size="15" />刷新</el-button>
    </div>
  </div>

  <div v-loading="loading" class="uni-area">
    <!-- 考生：申请 -->
    <template v-if="isCandidate">
      <div class="uni-grid">
        <section class="panel">
          <div class="panel-head"><h3><Building2 :size="16" />提交院校账号申请</h3></div>
          <el-form label-position="top" @submit.prevent>
            <el-form-item label="院校">
              <el-select v-model="applyForm.university_id" filterable placeholder="搜索并选择院校" style="width: 100%">
                <el-option
                  v-for="item in options"
                  :key="item.id"
                  :label="`${item.name}（${item.region} · ${item.city}）`"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="资质编号">
              <el-input v-model="applyForm.license_no" maxlength="80" placeholder="如：招生许可证号 / 院校代码" />
            </el-form-item>
            <el-form-item label="联系人">
              <el-input v-model="applyForm.contact_name" maxlength="40" placeholder="招生办联系人" />
            </el-form-item>
            <el-form-item label="联系电话">
              <el-input v-model="applyForm.contact_phone" maxlength="30" placeholder="座机或手机" />
            </el-form-item>
            <el-form-item label="备注">
              <el-input v-model="applyForm.remark" type="textarea" :rows="2" maxlength="200" placeholder="可选" />
            </el-form-item>
            <el-button type="primary" @click="submitApplication">提交申请</el-button>
          </el-form>
        </section>

        <section class="panel">
          <div class="panel-head"><h3><Clock3 :size="16" />我的申请</h3></div>
          <el-empty v-if="!myApplications.length" description="还没有提交过申请" :image-size="80" />
          <div v-for="item in myApplications" :key="item.id" class="apply-row">
            <div>
              <strong>{{ item.university_name }}</strong>
              <p>{{ item.license_no }} · {{ item.contact_name }} · {{ timeText(item.created_at) }}</p>
              <p v-if="item.remark" class="muted">审核备注：{{ item.remark }}</p>
            </div>
            <el-tag :type="statusType(item.status)">{{ statusText(item.status) }}</el-tag>
          </div>
        </section>
      </div>
    </template>

    <!-- 院校管理员：本校资料 -->
    <template v-else-if="isUniversity && selfUniversity">
      <section class="panel">
        <div class="panel-head">
          <h3><Building2 :size="16" />{{ selfUniversity.name }}</h3>
          <el-tag :type="selfUniversity.status === 'published' ? 'success' : 'info'">
            {{ selfUniversity.status === "published" ? "已发布" : "已下线" }}
          </el-tag>
        </div>
        <div class="readonly-grid">
          <div><span>地区</span><strong>{{ selfUniversity.region }} · {{ selfUniversity.city }}</strong></div>
          <div><span>层次</span><strong>{{ selfUniversity.level }}</strong></div>
          <div><span>类型</span><strong>{{ selfUniversity.category }}</strong></div>
          <div><span>专业组</span><strong>{{ selfUniversity.groups }} 个</strong></div>
        </div>
        <el-form label-position="top" @submit.prevent>
          <el-form-item label="院校简介">
            <el-input v-model="selfForm.description" type="textarea" :rows="4" maxlength="500" show-word-limit />
          </el-form-item>
          <el-form-item label="招生入口">
            <el-input v-model="selfForm.official_url" maxlength="500" placeholder="https://..." />
          </el-form-item>
          <el-button type="primary" @click="saveSelf">保存本校资料</el-button>
        </el-form>
      </section>
    </template>

    <!-- 运营/管理员 -->
    <template v-else-if="isOps">
      <section class="panel">
        <div class="panel-head">
          <h3><ShieldCheck :size="16" />院校账号审核</h3>
          <span class="muted">共 {{ applications.length }} 条</span>
        </div>
        <el-table :data="applications" size="small" empty-text="暂无申请">
          <el-table-column prop="university_name" label="院校" min-width="150" />
          <el-table-column label="申请人" min-width="160">
            <template #default="{ row }">{{ row.applicant_name }}<br /><span class="muted">{{ row.applicant_email }}</span></template>
          </el-table-column>
          <el-table-column prop="license_no" label="资质编号" min-width="130" />
          <el-table-column prop="contact_name" label="联系人" width="90" />
          <el-table-column prop="contact_phone" label="电话" width="130" />
          <el-table-column label="状态" width="90">
            <template #default="{ row }"><el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag></template>
          </el-table-column>
          <el-table-column label="提交时间" width="140">
            <template #default="{ row }">{{ timeText(row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="150" fixed="right">
            <template #default="{ row }">
              <template v-if="row.status === 'pending'">
                <el-button link type="success" @click="openReview(row, 'approved')">通过</el-button>
                <el-button link type="danger" @click="openReview(row, 'rejected')">驳回</el-button>
              </template>
              <span v-else class="muted">{{ row.remark || "—" }}</span>
            </template>
          </el-table-column>
        </el-table>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h3><Building2 :size="16" />院校库</h3>
          <div>
            <el-button type="primary" size="small" @click="openCreate">新增院校</el-button>
          </div>
        </div>
        <el-table :data="universities" size="small" empty-text="暂无院校">
          <el-table-column prop="name" label="院校" min-width="170" />
          <el-table-column label="地区" width="130">
            <template #default="{ row }">{{ row.region }} · {{ row.city }}</template>
          </el-table-column>
          <el-table-column prop="level" label="层次" width="120" />
          <el-table-column prop="category" label="类型" width="90" />
          <el-table-column label="专业组" width="80" align="center">
            <template #default="{ row }">{{ row.groups }}</template>
          </el-table-column>
          <el-table-column label="管理员" min-width="150">
            <template #default="{ row }"><span class="muted">{{ row.owner_email || "未绑定" }}</span></template>
          </el-table-column>
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.status === 'published' ? 'success' : 'info'">
                {{ row.status === "published" ? "已发布" : "已下线" }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="90" fixed="right">
            <template #default="{ row }"><el-button link type="primary" @click="openEdit(row)">编辑</el-button></template>
          </el-table-column>
        </el-table>
      </section>
    </template>

    <el-empty v-else description="当前账号没有可用的院校功能" />
  </div>

  <el-dialog v-model="reviewDialog.visible" :title="reviewDialog.decision === 'approved' ? '通过申请' : '驳回申请'" width="min(460px, 92vw)">
    <p v-if="reviewDialog.application">
      {{ reviewDialog.application.university_name }} · {{ reviewDialog.application.applicant_name }}
    </p>
    <el-input v-model="reviewDialog.note" type="textarea" :rows="3" maxlength="200" placeholder="审核备注（可选，会写入审计和申请人可见备注）" />
    <template #footer>
      <el-button @click="reviewDialog.visible = false">取消</el-button>
      <el-button :type="reviewDialog.decision === 'approved' ? 'success' : 'danger'" :loading="reviewDialog.busy" @click="confirmReview">
        {{ reviewDialog.decision === "approved" ? "确认通过" : "确认驳回" }}
      </el-button>
    </template>
  </el-dialog>

  <el-dialog v-model="universityDialog.visible" :title="universityDialog.mode === 'create' ? '新增院校' : '编辑院校'" width="min(620px, 94vw)">
    <el-form label-position="top">
      <div class="form-grid">
        <el-form-item label="院校名称"><el-input v-model="universityDialog.form.name" maxlength="80" /></el-form-item>
        <el-form-item label="城市"><el-input v-model="universityDialog.form.city" maxlength="30" /></el-form-item>
        <el-form-item label="省份"><el-input v-model="universityDialog.form.region" maxlength="20" /></el-form-item>
        <el-form-item label="层次"><el-input v-model="universityDialog.form.level" maxlength="30" /></el-form-item>
        <el-form-item label="类型"><el-input v-model="universityDialog.form.category" maxlength="30" /></el-form-item>
        <el-form-item label="状态">
          <el-select v-model="universityDialog.form.status" style="width: 100%">
            <el-option label="已发布" value="published" />
            <el-option label="已下线" value="offline" />
          </el-select>
        </el-form-item>
      </div>
      <el-form-item label="简介">
        <el-input v-model="universityDialog.form.description" type="textarea" :rows="3" maxlength="500" show-word-limit />
      </el-form-item>
      <el-form-item label="招生入口">
        <el-input v-model="universityDialog.form.official_url" maxlength="500" placeholder="https://..." />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="universityDialog.visible = false">取消</el-button>
      <el-button type="primary" :loading="universityDialog.busy" @click="saveUniversity">保存</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.uni-area {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.uni-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  gap: 18px;
}
@media (max-width: 900px) {
  .uni-grid {
    grid-template-columns: 1fr;
  }
}
.panel {
  background: #fff;
  border: 1px solid #e4e9f2;
  border-radius: 16px;
  padding: 20px 22px;
  box-shadow: 0 8px 24px rgba(31, 56, 100, 0.05);
}
.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}
.panel-head h3 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: 16px;
}
.apply-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px dashed #e4e9f2;
}
.apply-row p {
  margin: 4px 0 0;
  color: #5f6b7a;
  font-size: 12px;
  line-height: 1.6;
}
.muted {
  color: #8a94a6;
  font-size: 12px;
}
.readonly-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}
.readonly-grid span {
  display: block;
  color: #8a94a6;
  font-size: 12px;
  margin-bottom: 4px;
}
.form-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0 14px;
}
@media (max-width: 760px) {
  .readonly-grid,
  .form-grid {
    grid-template-columns: 1fr 1fr;
  }
}
</style>
