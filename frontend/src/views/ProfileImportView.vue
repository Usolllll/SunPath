<script setup lang="ts">
import { onMounted, ref } from "vue";
import { Download, FileSpreadsheet, RefreshCw, Upload } from "lucide-vue-next";
import { ElMessage } from "element-plus/es/components/message/index";
import { api } from "../api";
import type { ScoreImportBatch, ScoreImportPreview, ScoreImportRow } from "../api/types";
import { downloadBlob } from "../utils/format";

const busy = ref(false);
const preview = ref<ScoreImportPreview | null>(null);
const batches = ref<ScoreImportBatch[]>([]);
const fileInput = ref<HTMLInputElement | null>(null);

function cell(row: ScoreImportRow, key: string) {
  const value = row.data?.[key];
  if (Array.isArray(value)) return value.join(" / ");
  return value === undefined || value === null || value === "" ? "—" : String(value);
}

function errorText(row: ScoreImportRow) {
  return row.errors.map((item) => `${item.field}: ${item.message}`).join("；");
}

async function loadHistory() {
  try {
    batches.value = (await api.importBatches()).data.items;
  } catch {
    batches.value = [];
  }
}

async function downloadTemplate() {
  try {
    const response = await api.importTemplate();
    downloadBlob(response.data, "成绩导入模板.csv");
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "模板下载失败");
  }
}

async function chooseFile(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = "";
  if (!file) return;
  if (file.size > 2 * 1024 * 1024) {
    ElMessage.warning("文件超过 2MB，请拆分后再导入");
    return;
  }
  if (!file.name.toLowerCase().endsWith(".csv")) {
    ElMessage.warning("请选择 CSV 文件");
    return;
  }
  busy.value = true;
  try {
    const content = await file.text();
    const response = await api.previewImport(file.name, content);
    preview.value = response.data;
    ElMessage.success(
      `校验完成：有效 ${response.data.batch.valid_rows} 行，错误 ${response.data.batch.invalid_rows} 行`,
    );
    await loadHistory();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "预览失败");
  } finally {
    busy.value = false;
  }
}

async function commit() {
  if (!preview.value) return;
  if (preview.value.batch.valid_rows === 0) {
    ElMessage.warning("没有有效行，无法导入");
    return;
  }
  busy.value = true;
  try {
    const response = await api.commitImport(preview.value.batch.id);
    ElMessage.success(`已用第 ${response.data.row_no} 行更新档案`);
    preview.value = null;
    await loadHistory();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "导入失败");
  } finally {
    busy.value = false;
  }
}

onMounted(loadHistory);
</script>

<template>
  <div class="page-heading">
    <div>
      <div class="eyebrow">SCORE IMPORT · VALIDATE BEFORE WRITE</div>
      <h1>成绩批量导入</h1>
      <p>
        先上传 CSV 预览校验，确认后再写入档案。多行记录会取最后一条有效行；单次最多 500 行、2MB。
      </p>
    </div>
    <div class="heading-actions">
      <el-button @click="downloadTemplate"><Download :size="15" />下载模板</el-button>
      <el-button type="primary" :loading="busy" @click="fileInput?.click()"><Upload :size="15" />选择 CSV</el-button>
      <input ref="fileInput" type="file" accept=".csv,text/csv" hidden @change="chooseFile" />
    </div>
  </div>

  <div v-loading="busy" class="import-area">
    <section v-if="preview" class="panel">
      <div class="panel-head">
        <h3><FileSpreadsheet :size="16" />{{ preview.batch.filename }}</h3>
        <div class="summary">
          <el-tag type="success">有效 {{ preview.batch.valid_rows }}</el-tag>
          <el-tag :type="preview.batch.invalid_rows ? 'danger' : 'info'">错误 {{ preview.batch.invalid_rows }}</el-tag>
        </div>
      </div>
      <el-table :data="preview.rows" size="small" max-height="420" empty-text="没有数据行">
        <el-table-column prop="row_no" label="行号" width="66" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'valid' ? 'success' : 'danger'" size="small">
              {{ row.status === "valid" ? "有效" : "错误" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="省份" width="80">
          <template #default="{ row }">{{ cell(row, "province") }}</template>
        </el-table-column>
        <el-table-column label="年份" width="76">
          <template #default="{ row }">{{ cell(row, "exam_year") }}</template>
        </el-table-column>
        <el-table-column label="总分" width="70">
          <template #default="{ row }">{{ cell(row, "score") }}</template>
        </el-table-column>
        <el-table-column label="位次" width="100">
          <template #default="{ row }">{{ cell(row, "rank") }}</template>
        </el-table-column>
        <el-table-column label="选科" min-width="150">
          <template #default="{ row }">{{ cell(row, "subjects") }}</template>
        </el-table-column>
        <el-table-column label="错误" min-width="220">
          <template #default="{ row }">
            <span v-if="!row.errors.length" class="muted">—</span>
            <span v-else class="error-text">{{ errorText(row) }}</span>
          </template>
        </el-table-column>
      </el-table>
      <div class="commit-bar">
        <span class="muted">确认后会覆盖当前档案的省份、年份、分数、位次、选科与偏好。</span>
        <el-button type="primary" :disabled="preview.batch.valid_rows === 0" @click="commit">确认导入</el-button>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <h3><RefreshCw :size="16" />最近导入</h3>
      </div>
      <el-table :data="batches" size="small" empty-text="还没有导入记录">
        <el-table-column prop="filename" label="文件" min-width="180" />
        <el-table-column prop="total_rows" label="总行数" width="80" align="center" />
        <el-table-column prop="valid_rows" label="有效" width="70" align="center" />
        <el-table-column prop="invalid_rows" label="错误" width="70" align="center" />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'committed' ? 'success' : 'warning'" size="small">
              {{ row.status === "committed" ? "已导入" : "仅预览" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="时间" width="150">
          <template #default="{ row }">{{ (row.created_at || "").replace("T", " ").slice(0, 16) || "—" }}</template>
        </el-table-column>
      </el-table>
    </section>
  </div>
</template>

<style scoped>
.import-area {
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
.summary {
  display: flex;
  gap: 8px;
}
.commit-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 14px;
}
.muted {
  color: #8a94a6;
  font-size: 12px;
}
.error-text {
  color: #c45656;
  font-size: 12px;
  line-height: 1.5;
}
</style>
