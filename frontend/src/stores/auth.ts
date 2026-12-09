import { computed, ref } from "vue";
import { defineStore } from "pinia";
import { api } from "../api";
import type { User } from "../api/types";
import { activeRoleOf, roleAllowed } from "../utils/roles";

export const useAuth = defineStore("auth", () => {
  const token = ref(localStorage.getItem("sunpath.token") || "");
  const user = ref<User | null>(null);
  const hydrated = ref(false);
  const roles = computed(() => user.value?.roles ?? []);
  /** 菜单与页面按最高角色生效，避免多角色账号把不相干入口并进来。 */
  const activeRole = computed(() => activeRoleOf(roles.value));

  function hasRole(...codes: string[]) {
    return roleAllowed(activeRole.value, codes);
  }

  function accept(data: { access_token: string; user: User }) {
    token.value = data.access_token;
    user.value = data.user;
    hydrated.value = true;
    localStorage.setItem("sunpath.token", data.access_token);
  }
  function clear() {
    token.value = "";
    user.value = null;
    hydrated.value = false;
    localStorage.removeItem("sunpath.token");
  }
  async function load() {
    if (token.value && !hydrated.value) {
      try {
        user.value = (await api.me()).data;
        hydrated.value = true;
      } catch {
        clear();
      }
    }
  }
  return { token, user, roles, activeRole, hydrated, hasRole, accept, clear, load };
});
