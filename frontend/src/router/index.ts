import { createRouter, createWebHistory } from "vue-router";
import { useAuth } from "../stores/auth";
const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/login",
      component: () => import("../views/AuthView.vue"),
      meta: { public: true, title: "登录" },
    },
    {
      path: "/",
      component: () => import("../layouts/AppLayout.vue"),
      children: [
        {
          path: "",
          name: "dashboard",
          component: () => import("../views/DashboardView.vue"),
          meta: { title: "规划概览", subtitle: "DASHBOARD" },
        },
        {
          path: "profile",
          component: () => import("../views/ProfileView.vue"),
          meta: { title: "考生画像", subtitle: "MY PROFILE", roles: ["candidate"] },
        },
        {
          path: "profile-import",
          component: () => import("../views/ProfileImportView.vue"),
          meta: { title: "成绩导入", subtitle: "SCORE IMPORT", roles: ["candidate"] },
        },
        {
          path: "profile-review",
          component: () => import("../views/ProfileReviewView.vue"),
          meta: { title: "加分与专项", subtitle: "POLICY REVIEW", roles: ["candidate", "operator", "admin"] },
        },
        {
          path: "study-abroad",
          component: () => import("../views/StudyAbroadView.vue"),
          meta: { title: "留学规划", subtitle: "STUDY ABROAD", roles: ["candidate"] },
        },
        {
          path: "data",
          component: () => import("../views/DataView.vue"),
          meta: { title: "招生数据中心", subtitle: "EXPLORER" },
        },
        {
          path: "analysis",
          component: () => import("../views/AnalysisView.vue"),
          meta: { title: "智能院校匹配", subtitle: "SMART MATCH", roles: ["candidate"] },
        },
        {
          path: "ai-chat",
          component: () => import("../views/AiChatView.vue"),
          meta: { title: "AI 问答", subtitle: "AI ASSISTANT", roles: ["candidate"] },
        },
        {
          path: "planner",
          component: () => import("../views/PlannerView.vue"),
          meta: { title: "志愿规划中心", subtitle: "MY PATH", roles: ["candidate"] },
        },
        {
          path: "plans",
          component: () => import("../views/PlansView.vue"),
          meta: { title: "我的志愿方案", subtitle: "SAVED PLANS", roles: ["candidate"] },
        },
        {
          path: "process",
          component: () => import("../views/ProcessView.vue"),
          meta: { title: "录取进程", subtitle: "ADMISSION PROCESS", roles: ["candidate"] },
        },
        {
          path: "notices",
          component: () => import("../views/NoticesView.vue"),
          meta: { title: "政策资讯", subtitle: "NOTICES" },
        },
        {
          path: "messages",
          component: () => import("../views/MessagesView.vue"),
          meta: { title: "消息中心", subtitle: "MESSAGES" },
        },
        {
          path: "favorites",
          component: () => import("../views/FavoritesView.vue"),
          meta: { title: "我的收藏", subtitle: "FAVORITES", roles: ["candidate"] },
        },
        {
          path: "quality",
          component: () => import("../views/QualityView.vue"),
          meta: { title: "数据质量", subtitle: "DATA QUALITY", roles: ["operator", "admin"] },
        },
        {
          path: "university-admin",
          component: () => import("../views/UniversityAdminView.vue"),
          meta: { title: "院校管理", subtitle: "SCHOOL ACCOUNT", roles: ["candidate", "university", "operator", "admin"] },
        },
        {
          path: "content-admin",
          component: () => import("../views/ContentAdminView.vue"),
          meta: { title: "内容发布", subtitle: "CONTENT", roles: ["operator", "admin"] },
        },
        {
          path: "major-admin",
          component: () => import("../views/MajorAdminView.vue"),
          meta: { title: "专业目录", subtitle: "MAJOR CATALOG", roles: ["operator", "admin"] },
        },
        {
          path: "faq",
          component: () => import("../views/FaqView.vue"),
          meta: { title: "常见问题", subtitle: "FAQ" },
        },
        {
          path: "account",
          component: () => import("../views/AccountView.vue"),
          meta: { title: "个人中心", subtitle: "ACCOUNT" },
        },
        {
          path: "403",
          component: () => import("../views/ForbiddenView.vue"),
          meta: { title: "无访问权限", subtitle: "FORBIDDEN" },
        },
      ],
    },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});
router.beforeEach(async (to) => {
  const auth = useAuth();
  await auth.load();
  if (!to.meta.public && !auth.token)
    return { path: "/login", query: { redirect: to.fullPath } };
  if (to.path === "/login" && auth.token) return "/";
  const roles = to.meta.roles as string[] | undefined;
  if (roles?.length && !auth.hasRole(...roles)) return { path: "/403" };
  document.title = `${to.meta.title || "阳光志愿"} · SunPath`;
});
export default router;
