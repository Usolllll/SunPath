<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { BookOpen, RefreshCw } from "lucide-vue-next";
import { ElMessage } from "element-plus/es/components/message/index";
import { api } from "../api";
import type { AdminMajor } from "../api/types";

const busy = ref(false);
const rows = ref<AdminMajor[]>([]);
const q = ref("");
const status = ref("");
const statusMap: Record<string, { text: string; type: "info" | "success" | "warning" }> = {
  draft: { text: "草稿", type: "info" },
  published: { text: "已发布", type: "success" },
  offline: { text: "已下线", type: "warning" },
};
const categories = ["工学", "理学", "经济学", "管理学", "文学", "医学", "法学", "教育学", "农学", "艺术学", "历史学", "哲学"];
const dialog = reactive({
  visible: false,
  mode: "create" as "create" | "edit",
  busy: false,
  form: {
    id: 0,
    name: "",
    code: "",
    category: "工学",
    major_class: "",
    study_what: "",
    fit_for: "",
    hard_where: "",
    career_where: "",
    riasec_main: "",
    riasec_secondary: "",
    source: "项目自撰摘要",
    as_of: "2026-12",
    status: "draft" as "draft" | "published" | "offline",
  },
});
const title = computed(() => (dialog.mode === "create" ? "新建专业卡" : "编辑专业卡"));

function timeText(value: string | null) {
  return value ? value.replace("T", " ").slice(0, 16) : "—";
}
async function load() {
  busy.value = true;
  try {
    const response = await api.opsMajors({ q: q.value.trim(), status: status.value, limit: 200 });
    rows.value = response.data.items;
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "专业目录加载失败");
  } finally {
    busy.value = false;
  }
}
function open(row?: AdminMajor) {
  dialog.mode = row ? "edit" : "create";
  dialog.form = row
    ? {
        id: row.id,
        name: row.name,
        code: row.code ?? "",
        category: row.category,
        major_class: row.major_class ?? "",
        study_what: row.study_what,
        fit_for: row.fit_for,
        hard_where: row.hard_where,
        career_where: row.career_where,
        riasec_main: row.riasec_main.join("、"),
        riasec_secondary: row.riasec_secondary.join("、"),
        source: row.source,
        as_of: row.as_of,
        status: row.status,
      }
    : {
        id: 0,
        name: "",
        code: "",
        category: "工学",
        major_class: "",
        study_what: "",
        fit_for: "",
        hard_where: "",
        career_where: "",
        riasec_main: "",
        riasec_secondary: "",
        source: "项目自撰摘要",
        as_of: "2026-12",
        status: "draft",
      };
  dialog.visible = true;
}
function splitList(value: string) {
  return value
    .split(/[、,，;；\s]+/)
    .map((item) => item.trim())
    .filter(Boolean)
    .slice(0, 6);
}
async function save() {
  const form = dialog.form;
  if (!form.name.trim() || !form.study_what.trim() || !form.fit_for.trim() || !form.hard_where.trim() || !form.career_where.trim()) {
    ElMessage.warning("专业名称、学什么、适合谁、难在哪、去哪里不能为空");
    return;
  }
  dialog.busy = true;
  const payload = {
    name: form.name.trim(),
    code: form.code.trim() || null,
    category: form.category,
    major_class: form.major_class.trim() || null,
    study_what: form.study_what.trim(),
    fit_for: form.fit_for.trim(),
    hard_where: form.hard_where.trim(),
    career_where: form.career_where.trim(),
    riasec_main: splitList(form.riasec_main),
    riasec_secondary: splitList(form.riasec_secondary),
    source: form.source.trim() || "项目自撰摘要",
    as_of: form.as_of.trim() || "2026-12",
    status: form.status,
  };
  try {
    if (dialog.mode === "create") {
      await api.createMajor(payload);
      ElMessage.success("专业卡已创建（草稿），发布后前台可见");
    } else {
      await api.updateMajor(form.id, payload);
      ElMessage.success("专业卡已更新，版本 +1");
    }
    dialog.visible = false;
    await load();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "保存失败");
  } finally {
    dialog.busy = false;
  }
}
async function toggle(row: AdminMajor) {
  const next = row.status === "published" ? "offline" : "published";
  try {
    await api.updateMajor(row.id, { status: next });
    ElMessage.success(next === "published" ? "已发布" : "已下线");
    await load();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "操作失败");
  }
}
onMounted(load);
</script>

<template>
  <div class="page-heading">
    <div>
      <div class="eyebrow">MAJOR CATALOG · DRAFT → PUBLISHED → OFFLINE</div>
      <h1>专业目录维护</h1>
      <p>维护专业介绍卡：草稿、发布、下线；每次更新版本号 +1。前台只展示已发布专业。</p>
    </div>
    <div class="heading-actions">
      <el-button :loading="busy" @click="load"><RefreshCw :size="15" />刷新</el-button>
    </div>
  </div>

  <div v-loading="busy" class="content-area">
    <section class="panel">
      <div class="panel-head major-head">
        <h3><BookOpen :size="16" />专业卡列表</h3>
        <div class="major-tools">
          <el-input v-model="q" size="small" placeholder="搜索专业名称" clearable style="width: 190px" @keyup.enter="load" />
          <el-select v-model="status" size="small" placeholder="全部状态" clearable style="width: 120px" @change="load">
            <el-option label="草稿" value="draft" />
            <el-option label="已发布" value="published" />
            <el-option label="已下线" value="offline" />
          </el-select>
          <el-button size="small" @click="load">查询</el-button>
          <el-button type="primary" size="small" @click="open()">新建专业</el-button>
        </div>
      </div>
      <el-table :data="rows" size="small" empty-text="暂无专业卡">
        <el-table-column prop="name" label="专业" min-width="180" />
        <el-table-column prop="category" label="门类" width="90" />
        <el-table-column prop="version" label="版本" width="70" />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="statusMap[row.status]?.type || 'info'" size="small">{{ statusMap[row.status]?.text || row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="更新时间" width="140">
          <template #default="{ row }">{{ timeText(row.updated_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="open(row)">编辑</el-button>
            <el-button v-if="row.status !== 'published'" link type="success" @click="toggle(row)">发布</el-button>
            <el-button v-else link type="warning" @click="toggle(row)">下线</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>
  </div>

  <el-dialog v-model="dialog.visible" :title="title" width="min(760px, 94vw)">
    <el-form label-position="top" class="major-form">
      <div class="grid-2">
        <el-form-item label="专业名称" required>
          <el-input v-model="dialog.form.name" maxlength="80" placeholder="例如：数据科学与大数据技术" />
        </el-form-item>
        <el-form-item label="专业代码">
          <el-input v-model="dialog.form.code" maxlength="20" placeholder="可留空" />
        </el-form-item>
        <el-form-item label="门类" required>
          <el-select v-model="dialog.form.category" style="width: 100%">
            <el-option v-for="item in categories" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="专业类">
          <el-input v-model="dialog.form.major_class" maxlength="40" placeholder="例如：计算机类" />
        </el-form-item>
      </div>
      <el-form-item label="学什么" required>
        <el-input v-model="dialog.form.study_what" type="textarea" :rows="2" maxlength="200" show-word-limit />
      </el-form-item>
      <el-form-item label="适合谁" required>
        <el-input v-model="dialog.form.fit_for" type="textarea" :rows="2" maxlength="200" show-word-limit />
      </el-form-item>
      <el-form-item label="难在哪" required>
        <el-input v-model="dialog.form.hard_where" type="textarea" :rows="2" maxlength="200" show-word-limit />
      </el-form-item>
      <el-form-item label="去哪里" required>
        <el-input v-model="dialog.form.career_where" type="textarea" :rows="2" maxlength="200" show-word-limit />
      </el-form-item>
      <div class="grid-2">
        <el-form-item label="RIASEC 主倾向">
          <el-input v-model="dialog.form.riasec_main" placeholder="例如：I、C" />
        </el-form-item>
        <el-form-item label="RIASEC 辅倾向">
          <el-input v-model="dialog.form.riasec_secondary" placeholder="例如：R" />
        </el-form-item>
        <el-form-item label="来源" required>
          <el-input v-model="dialog.form.source" maxlength="120" />
        </el-form-item>
        <el-form-item label="截止时间" required>
          <el-input v-model="dialog.form.as_of" maxlength="20" placeholder="2026-12" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="dialog.form.status" style="width: 100%">
            <el-option label="草稿" value="draft" />
            <el-option label="已发布" value="published" />
            <el-option label="已下线" value="offline" />
          </el-select>
        </el-form-item>
      </div>
    </el-form>
    <template #footer>
      <el-button @click="dialog.visible = false">取消</el-button>
      <el-button type="primary" :loading="dialog.busy" @click="save">保存</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.major-head {
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.major-tools {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.major-form :deep(.el-form-item) {
  margin-bottom: 12px;
}
.grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 16px;
}
@media (max-width: 720px) {
  .grid-2 {
    grid-template-columns: 1fr;
  }
}
</style>
