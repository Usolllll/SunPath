import { computed, ref } from "vue";
import { defineStore } from "pinia";
import { api } from "../api";
import type { User } from "../api/types";

export const useAuth = defineStore("auth", () => {
  const token = ref(localStorage.getItem("sunpath.token") || "");
  const user = ref<User | null>(null);
  const hydrated = ref(false);
  const roles = computed(() => user.value?.roles ?? []);

  /** admin 视为拥有全部角色；其余按角色交集判断。 */
  function hasRole(...codes: string[]) {
    if (!codes.length) return true;
    if (roles.value.includes("admin")) return true;
    return codes.some((code) => roles.value.includes(code));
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
  return { token, user, roles, hydrated, hasRole, accept, clear, load };
});
