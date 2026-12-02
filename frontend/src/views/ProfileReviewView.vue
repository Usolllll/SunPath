<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { BadgeCheck, ClipboardCheck, RefreshCw, ShieldCheck } from "lucide-vue-next";
import { ElMessage } from "element-plus/es/components/message/index";
import { api } from "../api";
import type { ProfileReview } from "../api/types";
import { useAuth } from "../stores/auth";

const auth = useAuth();
const isOps = computed(() => auth.hasRole("operator", "admin"));
const busy = ref(false);
const mine = ref<ProfileReview[]>([]);
const pending = ref<ProfileReview[]>([]);
const form = reactive({
  type: "bonus" as "bonus" | "special",
  bonus_points: 5,
  bonus_type: "minority",
  special_programs: ["国家专项"] as string[],
});
const dialog = reactive({
  visible: false,
  review: null as ProfileReview | null,
  decision: "approved" as "approved" | "rejected",
  note: "",
  busy: false,
});
const bonusTypes = [
  { value: "minority", label: "少数民族" },
  { value: "martyr", label: "烈士子女" },
  { value: "overseas_chinese", label: "归侨/华侨子女" },
  { value: "veteran", label: "退役军人" },
  { value: "other", label: "其他" },
];
const programs = ["国家专项", "地方专项", "高校专项"];
const statusMap: Record<string, { text: string; type: "warning" | "success" | "danger" }> = {
  pending: { text: "待审核", type: "warning" },
  approved: { text: "已通过", type: "success" },
  rejected: { text: "已驳回", type: "danger" },
};

function typeText(type: string) {
  return type === "bonus" ? "政策性加分" : "专项资格";
}
function payloadText(review: ProfileReview) {
  if (review.type === "bonus") {
    const points = review.payload?.bonus_points ?? "—";
    const type = bonusTypes.find((item) => item.value === review.payload?.bonus_type)?.label;
    return `加分 ${points} 分${type ? ` · ${type}` : ""}`;
  }
  const list = (review.payload?.special_programs as string[]) || [];
  return list.join(" / ") || "—";
}
function timeText(value: string | null) {
  return value ? value.replace("T", " ").slice(0, 16) : "—";
}

async function load() {
  busy.value = true;
  try {
    if (isOps.value) {
      pending.value = (await api.opsProfileReviews({ limit: 100 })).data.items;
    } else {
      const [mineResponse, profileResponse] = await Promise.all([
        api.myProfileReviews(),
        api.me(),
      ]);
      mine.value = mineResponse.data.items;
      const profile = profileResponse.data.profile;
      if (profile?.bonus_type && profile.bonus_type !== "none") form.bonus_type = profile.bonus_type;
      if (profile?.special_programs?.length) form.special_programs = [...profile.special_programs];
    }
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "加载失败");
  } finally {
    busy.value = false;
  }
}

async function submit() {
  if (form.type === "bonus" && (!form.bonus_points || form.bonus_points <= 0)) {
    ElMessage.warning("加分分值要大于 0");
    return;
  }
  if (form.type === "special" && !form.special_programs.length) {
    ElMessage.warning("至少选择一个专项资格");
    return;
  }
  busy.value = true;
  try {
    await api.submitProfileReview(
      form.type === "bonus"
        ? { type: "bonus", bonus_points: form.bonus_points, bonus_type: form.bonus_type }
        : { type: "special", special_programs: form.special_programs },
    );
    ElMessage.success("已提交，等待运营审核");
    await load();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "提交失败");
  } finally {
    busy.value = false;
  }
}

function openReview(review: ProfileReview, decision: "approved" | "rejected") {
  dialog.review = review;
  dialog.decision = decision;
  dialog.note = "";
  dialog.visible = true;
}

async function confirmReview() {
  if (!dialog.review) return;
  dialog.busy = true;
  try {
    await api.reviewProfileReview(dialog.review.id, {
      decision: dialog.decision,
      note: dialog.note.trim() || null,
    });
    ElMessage.success("审核已提交");
    dialog.visible = false;
    await load();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "审核失败");
  } finally {
    dialog.busy = false;
  }
}

onMounted(load);
</script>

<template>
  <div class="page-heading">
    <div>
      <div class="eyebrow">POLICY BONUS &amp; SPECIAL PROGRAMS</div>
      <h1>{{ isOps ? "加分与专项资格审核" : "加分与专项资格" }}</h1>
      <p>
        {{
          isOps
            ? "审核考生提交的政策性加分和专项资格；通过后才写回档案并参与推荐位次测算。"
            : "加分和专项资格先提交审核；只有审核通过后才会参与推荐位次测算，档案里会标注审核状态。"
        }}
      </p>
    </div>
    <div class="heading-actions">
      <el-button :loading="busy" @click="load"><RefreshCw :size="15" />刷新</el-button>
    </div>
  </div>

  <div v-loading="busy" class="review-area">
    <template v-if="isOps">
      <section class="panel">
        <div class="panel-head">
          <h3><ClipboardCheck :size="16" />待审核记录</h3>
          <span class="muted">共 {{ pending.filter((item) => item.status === "pending").length }} 条待处理</span>
        </div>
        <el-table :data="pending" size="small" empty-text="暂无记录">
          <el-table-column label="考生" min-width="160">
            <template #default="{ row }">
              {{ row.applicant_name }}<br /><span class="muted">{{ row.applicant_email }}</span>
            </template>
          </el-table-column>
          <el-table-column label="类型" width="110">
            <template #default="{ row }">{{ typeText(row.type) }}</template>
          </el-table-column>
          <el-table-column label="提交内容" min-width="200">
            <template #default="{ row }">{{ payloadText(row) }}</template>
          </el-table-column>
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="statusMap[row.status]?.type || 'warning'" size="small">{{ statusMap[row.status]?.text || row.status }}</el-tag>
            </template>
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
    </template>

    <template v-else>
      <div class="review-grid">
        <section class="panel">
          <div class="panel-head"><h3><BadgeCheck :size="16" />提交审核</h3></div>
          <el-form label-position="top" @submit.prevent>
            <el-form-item label="类型">
              <el-radio-group v-model="form.type">
                <el-radio-button value="bonus">政策性加分</el-radio-button>
                <el-radio-button value="special">专项资格</el-radio-button>
              </el-radio-group>
            </el-form-item>
            <template v-if="form.type === 'bonus'">
              <el-form-item label="加分分值（0–20）">
                <el-input-number v-model="form.bonus_points" :min="1" :max="20" />
              </el-form-item>
              <el-form-item label="加分类型">
                <el-select v-model="form.bonus_type" style="width: 100%">
                  <el-option v-for="item in bonusTypes" :key="item.value" :label="item.label" :value="item.value" />
                </el-select>
              </el-form-item>
            </template>
            <template v-else>
              <el-form-item label="专项资格（可多选）">
                <el-checkbox-group v-model="form.special_programs">
                  <el-checkbox v-for="item in programs" :key="item" :value="item">{{ item }}</el-checkbox>
                </el-checkbox-group>
              </el-form-item>
            </template>
            <el-button type="primary" @click="submit">提交审核</el-button>
          </el-form>
          <p class="tip">提示：审核通过前不会改变推荐位次；修改档案里的加分/专项会重新进入待审核。</p>
        </section>

        <section class="panel">
          <div class="panel-head"><h3><ShieldCheck :size="16" />我的审核记录</h3></div>
          <el-empty v-if="!mine.length" description="还没有提交过审核" :image-size="80" />
          <div v-for="item in mine" :key="item.id" class="review-row">
            <div>
              <strong>{{ typeText(item.type) }}</strong>
              <p>{{ payloadText(item) }}</p>
              <p v-if="item.remark" class="muted">审核备注：{{ item.remark }}</p>
            </div>
            <el-tag :type="statusMap[item.status]?.type || 'warning'">{{ statusMap[item.status]?.text || item.status }}</el-tag>
          </div>
        </section>
      </div>
    </template>
  </div>

  <el-dialog v-model="dialog.visible" :title="dialog.decision === 'approved' ? '通过审核' : '驳回审核'" width="min(460px, 92vw)">
    <p v-if="dialog.review">{{ dialog.review.applicant_name }} · {{ typeText(dialog.review.type) }} · {{ payloadText(dialog.review) }}</p>
    <el-input v-model="dialog.note" type="textarea" :rows="3" maxlength="200" placeholder="审核备注（可选）" />
    <template #footer>
      <el-button @click="dialog.visible = false">取消</el-button>
      <el-button :type="dialog.decision === 'approved' ? 'success' : 'danger'" :loading="dialog.busy" @click="confirmReview">
        {{ dialog.decision === "approved" ? "确认通过" : "确认驳回" }}
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.review-area {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.review-grid {
  display: grid;
  grid-template-columns: minmax(0, 0.95fr) minmax(0, 1.05fr);
  gap: 18px;
}
@media (max-width: 900px) {
  .review-grid {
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
.review-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px dashed #e4e9f2;
}
.review-row p {
  margin: 4px 0 0;
  color: #5f6b7a;
  font-size: 12px;
}
.muted {
  color: #8a94a6;
  font-size: 12px;
}
.tip {
  margin-top: 14px;
  color: #8a94a6;
  font-size: 12px;
  line-height: 1.7;
}
</style>
