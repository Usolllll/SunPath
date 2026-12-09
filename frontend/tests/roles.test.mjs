import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import assert from "node:assert/strict";
import { test } from "node:test";
import ts from "typescript";

const source = readFileSync(new URL("../src/utils/roles.ts", import.meta.url), "utf8");
const compiled = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, esModuleInterop: true },
}).outputText;
const exports = {};
new Function("require", "exports", compiled)(
  createRequire(import.meta.url),
  exports,
);
const { activeRoleOf, roleAllowed } = exports;

test("多角色账号按最高角色展示菜单", () => {
  assert.equal(activeRoleOf(["candidate", "university"]), "university");
  assert.equal(activeRoleOf(["candidate", "operator"]), "operator");
  assert.equal(activeRoleOf(["candidate", "admin"]), "admin");
  assert.equal(activeRoleOf(["candidate"]), "candidate");
});

test("管理员不显示考生入口，但保留管理入口", () => {
  const role = activeRoleOf(["candidate", "admin"]);
  assert.equal(roleAllowed(role, ["candidate"]), false);
  assert.equal(roleAllowed(role, ["operator", "admin"]), true);
});

test("院校管理员不显示考生和运营入口", () => {
  const role = activeRoleOf(["candidate", "university"]);
  assert.equal(roleAllowed(role, ["candidate"]), false);
  assert.equal(roleAllowed(role, ["operator", "admin"]), false);
  assert.equal(roleAllowed(role, ["candidate", "university"]), true);
});

test("考生只能看到考生入口", () => {
  const role = activeRoleOf(["candidate"]);
  assert.equal(roleAllowed(role, ["candidate"]), true);
  assert.equal(roleAllowed(role, ["operator", "admin"]), false);
  assert.equal(roleAllowed(role, []), true);
});
