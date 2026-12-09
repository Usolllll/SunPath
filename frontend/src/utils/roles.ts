/**
 * 角色优先级：一个账号可能同时挂多个角色（例如院校账号由考生申请升级而来），
 * 但同一时刻只按最高的那个角色展示菜单，避免“招生办看到考生画像”这种串入口。
 */
export const ROLE_PRIORITY = ["admin", "operator", "university", "candidate"] as const;

export type RoleCode = (typeof ROLE_PRIORITY)[number];

export function activeRoleOf(roles: readonly string[] | null | undefined): RoleCode {
  const owned = new Set(roles ?? []);
  const matched = ROLE_PRIORITY.find((role) => owned.has(role));
  return matched ?? "candidate";
}

/** 页面/菜单是否对当前生效角色开放；codes 为空表示所有登录用户可见。 */
export function roleAllowed(activeRole: RoleCode, codes: readonly string[] | null | undefined): boolean {
  if (!codes || !codes.length) return true;
  return codes.includes(activeRole);
}
