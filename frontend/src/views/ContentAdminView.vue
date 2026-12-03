<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { FileText, Megaphone, RefreshCw } from "lucide-vue-next";
import { ElMessage } from "element-plus/es/components/message/index";
import { api } from "../api";
import type { AdminAnnouncement, AdminCharter, UniversityOption } from "../api/types";

const activeTab = ref("announcements");
const busy = ref(false);
const announcements = ref<AdminAnnouncement[]>([]);
const charters = ref<AdminCharter[]>([]);
const universities = ref<UniversityOption[]>([]);

const announcementDialog = reactive({
  visible: false,
  mode: "create" as "create" | "edit",
  busy: false,
  form: {
    id: 0,
    category: "政策公告",
    title: "",
    summary: "",
    source: "",
    source_url: "",
    tags: "",
    publish_date: new Date().toISOString().slice(0, 10),
    status: "draft" as "draft" | "published" | "offline",
  },
});

const charterDialog = reactive({
  visible: false,
  mode: "create" as "create" | "edit",
  busy: false,
  form: {
    id: 0,
    university_id: undefined as number | undefined,
    year: 2026,
    title: "",
    content: "",
    attachment_url: "",
    status: "draft" as "draft" | "published" | "offline",
  },
});

const statusMap: Record<string, { text: string; type: "info" | "success" | "warning" }> = {
  draft: { text: "草稿", type: "info" },
  published: { text: "已发布", type: "success" },
  offline: { text: "已下线", type: "warning" },
};
const universityName = computed(() => {
  const map = new Map(universities.value.map((item) => [item.id, item.name]));
  return (id: number) => map.get(id) || `院校 #${id}`;
});

function timeText(value: string | null) {
  return value ? value.replace("T", " ").slice(0, 16) : "—";
}

async function load() {
  busy.value = true;
  try {
    const [announcementResponse, charterResponse, optionResponse] = await Promise.all([
      api.opsAnnouncements({ limit: 100 }),
      api.opsCharters(),
      api.universityOptions(),
    ]);
    announcements.value = announcementResponse.data.items;
    charters.value = charterResponse.data.items;
    universities.value = optionResponse.data.items;
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "内容加载失败");
  } finally {
    busy.value = false;
  }
}

function openAnnouncement(row?: AdminAnnouncement) {
  announcementDialog.mode = row ? "edit" : "create";
  announcementDialog.form = row
    ? {
        id: row.id,
        category: row.category,
        title: row.title,
        summary: row.summary,
        source: row.source ?? "",
        source_url: row.source_url ?? "",
        tags: row.tags.join("、"),
        publish_date: row.publish_date,
        status: row.status,
      }
    : {
        id: 0,
        category: "政策公告",
        title: "",
        summary: "",
        source: "",
        source_url: "",
        tags: "",
        publish_date: new Date().toISOString().slice(0, 10),
        status: "draft",
      };
  announcementDialog.visible = true;
}

async function saveAnnouncement() {
  const form = announcementDialog.form;
  if (!form.title.trim() || !form.summary.trim() || !form.publish_date) {
    ElMessage.warning("标题、摘要和发布日期不能为空");
    return;
  }
  announcementDialog.busy = true;
  const payload = {
    category: form.category.trim(),
    title: form.title.trim(),
    summary: form.summary.trim(),
    source: form.source.trim() || null,
    source_url: form.source_url.trim() || null,
    tags: form.tags.split(/[、,，]/).map((item) => item.trim()).filter(Boolean).slice(0, 5),
    publish_date: form.publish_date,
    status: form.status,
  };
  try {
    if (announcementDialog.mode === "create") {
      await api.createAnnouncement(payload);
      ElMessage.success("公告已创建");
    } else {
      await api.updateAnnouncement(form.id, payload);
      ElMessage.success("公告已更新");
    }
    announcementDialog.visible = false;
    await load();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "保存失败");
  } finally {
    announcementDialog.busy = false;
  }
}

async function setAnnouncementStatus(row: AdminAnnouncement, status: "published" | "offline") {
  try {
    await api.updateAnnouncement(row.id, { status });
    ElMessage.success(status === "published" ? "已发布" : "已下线");
    await load();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "操作失败");
  }
}

function openCharter(row?: AdminCharter) {
  charterDialog.mode = row ? "edit" : "create";
  charterDialog.form = row
    ? {
        id: row.id,
        university_id: row.university_id,
        year: row.year,
        title: row.title,
        content: row.content ?? "",
        attachment_url: row.attachment_url ?? "",
        status: row.status,
      }
    : {
        id: 0,
        university_id: undefined,
        year: 2026,
        title: "",
        content: "",
        attachment_url: "",
        status: "draft",
      };
  charterDialog.visible = true;
}

async function saveCharter() {
  const form = charterDialog.form;
  if (!form.university_id || !form.year || !form.title.trim()) {
    ElMessage.warning("院校、年份和标题不能为空");
    return;
  }
  charterDialog.busy = true;
  try {
    if (charterDialog.mode === "create") {
      await api.createCharter({
        university_id: form.university_id,
        year: form.year,
        title: form.title.trim(),
        content: form.content.trim() || null,
        attachment_url: form.attachment_url.trim() || null,
        status: form.status,
      });
      ElMessage.success("章程已创建");
    } else {
      await api.updateCharter(form.id, {
        year: form.year,
        title: form.title.trim(),
        content: form.content.trim() || null,
        attachment_url: form.attachment_url.trim() || null,
        status: form.status,
      });
      ElMessage.success("章程已更新");
    }
    charterDialog.visible = false;
    await load();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "保存失败");
  } finally {
    charterDialog.busy = false;
  }
}

async function setCharterStatus(row: AdminCharter, status: "published" | "offline") {
  try {
    await api.updateCharter(row.id, { status });
    ElMessage.success(status === "published" ? "已发布" : "已下线");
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
      <div class="eyebrow">CONTENT PUBLISH · DRAFT → PUBLISHED → OFFLINE</div>
      <h1>内容发布</h1>
      <p>公告和招生章程先存草稿，确认后再发布；前台只展示已发布内容，发布/下线都会写审计。</p>
    </div>
    <div class="heading-actions">
      <el-button :loading="busy" @click="load"><RefreshCw :size="15" />刷新</el-button>
    </div>
  </div>

  <div v-loading="busy" class="content-area">
    <el-tabs v-model="activeTab">
      <el-tab-pane label="公告发布" name="announcements">
        <section class="panel">
          <div class="panel-head">
            <h3><Megaphone :size="16" />公告列表</h3>
            <el-button type="primary" size="small" @click="openAnnouncement()">新建公告</el-button>
          </div>
          <el-table :data="announcements" size="small" empty-text="暂无公告">
            <el-table-column prop="title" label="标题" min-width="220" />
            <el-table-column prop="category" label="分类" width="110" />
            <el-table-column prop="publish_date" label="发布日期" width="110" />
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="statusMap[row.status]?.type || 'info'" size="small">{{ statusMap[row.status]?.text || row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="发布时间" width="140">
              <template #default="{ row }">{{ timeText(row.published_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="190" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openAnnouncement(row)">编辑</el-button>
                <el-button v-if="row.status !== 'published'" link type="success" @click="setAnnouncementStatus(row, 'published')">发布</el-button>
                <el-button v-else link type="warning" @click="setAnnouncementStatus(row, 'offline')">下线</el-button>
              </template>
            </el-table-column>
          </el-table>
        </section>
      </el-tab-pane>

      <el-tab-pane label="招生章程 / 计划" name="charters">
        <section class="panel">
          <div class="panel-head">
            <h3><FileText :size="16" />章程与计划版本</h3>
            <el-button type="primary" size="small" @click="openCharter()">新建版本</el-button>
          </div>
          <el-table :data="charters" size="small" empty-text="暂无章程">
            <el-table-column label="院校" min-width="180">
              <template #default="{ row }">{{ row.university_name || universityName(row.university_id) }}</template>
            </el-table-column>
            <el-table-column prop="year" label="年份" width="80" />
            <el-table-column prop="title" label="标题" min-width="220" />
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="statusMap[row.status]?.type || 'info'" size="small">{{ statusMap[row.status]?.text || row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="发布时间" width="140">
              <template #default="{ row }">{{ timeText(row.published_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="190" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openCharter(row)">编辑</el-button>
                <el-button v-if="row.status !== 'published'" link type="success" @click="setCharterStatus(row, 'published')">发布</el-button>
                <el-button v-else link type="warning" @click="setCharterStatus(row, 'offline')">下线</el-button>
              </template>
            </el-table-column>
          </el-table>
          <p class="tip">同院校同年份可以有多个版本，前台取最近发布的版本；历史版本保留可追溯。</p>
        </section>
      </el-tab-pane>
    </el-tabs>
  </div>

  <el-dialog v-model="announcementDialog.visible" :title="announcementDialog.mode === 'create' ? '新建公告' : '编辑公告'" width="min(620px, 94vw)">
    <el-form label-position="top">
      <div class="form-grid">
        <el-form-item label="分类"><el-input v-model="announcementDialog.form.category" maxlength="20" /></el-form-item>
        <el-form-item label="发布日期"><el-date-picker v-model="announcementDialog.form.publish_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" /></el-form-item>
        <el-form-item label="状态">
          <el-select v-model="announcementDialog.form.status" style="width: 100%">
            <el-option label="草稿" value="draft" />
            <el-option label="已发布" value="published" />
            <el-option label="已下线" value="offline" />
          </el-select>
        </el-form-item>
      </div>
      <el-form-item label="标题"><el-input v-model="announcementDialog.form.title" maxlength="120" /></el-form-item>
      <el-form-item label="摘要"><el-input v-model="announcementDialog.form.summary" type="textarea" :rows="3" maxlength="500" show-word-limit /></el-form-item>
      <div class="form-grid">
        <el-form-item label="来源"><el-input v-model="announcementDialog.form.source" maxlength="80" /></el-form-item>
        <el-form-item label="来源链接"><el-input v-model="announcementDialog.form.source_url" maxlength="500" /></el-form-item>
        <el-form-item label="标签（顿号分隔）"><el-input v-model="announcementDialog.form.tags" maxlength="100" /></el-form-item>
      </div>
    </el-form>
    <template #footer>
      <el-button @click="announcementDialog.visible = false">取消</el-button>
      <el-button type="primary" :loading="announcementDialog.busy" @click="saveAnnouncement">保存</el-button>
    </template>
  </el-dialog>

  <el-dialog v-model="charterDialog.visible" :title="charterDialog.mode === 'create' ? '新建章程版本' : '编辑章程版本'" width="min(680px, 94vw)">
    <el-form label-position="top">
      <div class="form-grid">
        <el-form-item label="院校">
          <el-select v-model="charterDialog.form.university_id" filterable placeholder="选择院校" style="width: 100%">
            <el-option v-for="item in universities" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="年份"><el-input-number v-model="charterDialog.form.year" :min="2024" :max="2030" style="width: 100%" /></el-form-item>
        <el-form-item label="状态">
          <el-select v-model="charterDialog.form.status" style="width: 100%">
            <el-option label="草稿" value="draft" />
            <el-option label="已发布" value="published" />
            <el-option label="已下线" value="offline" />
          </el-select>
        </el-form-item>
      </div>
      <el-form-item label="标题"><el-input v-model="charterDialog.form.title" maxlength="120" /></el-form-item>
      <el-form-item label="正文"><el-input v-model="charterDialog.form.content" type="textarea" :rows="6" maxlength="5000" show-word-limit /></el-form-item>
      <el-form-item label="附件链接"><el-input v-model="charterDialog.form.attachment_url" maxlength="500" placeholder="https://..." /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="charterDialog.visible = false">取消</el-button>
      <el-button type="primary" :loading="charterDialog.busy" @click="saveCharter">保存</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.content-area {
  display: flex;
  flex-direction: column;
  gap: 18px;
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
.form-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0 14px;
}
@media (max-width: 760px) {
  .form-grid {
    grid-template-columns: 1fr;
  }
}
.tip {
  margin: 10px 0 0;
  color: #8a94a6;
  font-size: 12px;
}
</style>
