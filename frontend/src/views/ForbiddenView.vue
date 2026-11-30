<script setup lang="ts">
import { useRouter } from "vue-router";
import { ShieldAlert } from "lucide-vue-next";
import { useAuth } from "../stores/auth";

const router = useRouter();
const auth = useAuth();
const roleText = () => {
  const labels: Record<string, string> = {
    candidate: "考生",
    university: "院校管理员",
    operator: "运营",
    admin: "系统管理员",
  };
  return (auth.roles || []).map((code: string) => labels[code] || code).join(" / ") || "未分配角色";
};
</script>

<template>
  <section class="forbidden">
    <ShieldAlert :size="44" :stroke-width="1.5" />
    <h1>当前账号没有访问权限</h1>
    <p>
      这个页面需要更高的角色权限。当前账号角色：<strong>{{ roleText() }}</strong>
    </p>
    <p class="forbidden-hint">如需访问，请联系系统管理员调整角色后再试。</p>
    <el-button type="primary" @click="router.replace('/')">返回工作台</el-button>
  </section>
</template>

<style scoped>
.forbidden {
  max-width: 640px;
  margin: 8vh auto;
  padding: 42px 36px;
  text-align: center;
  background: #fff;
  border: 1px solid #e4e9f2;
  border-radius: 18px;
  box-shadow: 0 12px 30px rgba(31, 56, 100, 0.08);
}
.forbidden h1 {
  margin: 14px 0 8px;
  font-size: 24px;
}
.forbidden p {
  color: #5f6b7a;
  line-height: 1.8;
}
.forbidden-hint {
  font-size: 13px;
  margin-bottom: 22px;
}
</style>
