# SunPath 老师检查交付包（2026-12-04）

阳光高考志愿智能填报系统，代码编写阶段 D1–D5 最终交付。

## 包内结构

```
SunPath_代码交付包_2026-12-04/
├─ README_老师检查.md        ← 本文件
├─ 检查清单.md               ← 一页纸检查点
├─ 启动老师检查版.bat          ← 一键启动（包内 Python + 已构建前端）
├─ start.bat / start.py      ← 开发模式启动
├─ backend/                  ← FastAPI 后端 + 演示数据库 sunpath.db
├─ frontend/                 ← Vue 3 前端（含构建产物 dist）
├─ Python311/                ← 便携 Python 3.11（老师检查版用）
├─ docs/                     ← 交付说明、演示与检查指南、RTM、验收核查报告
├─ 设计文档/                  ← 概要设计说明书、数据库设计说明书、ER 图、数据字典
├─ 过程记录/                  ← D1–D5 完成记录、五天排期与任务表
└─ 验收证据/                  ← pytest / vitest / build 日志、测试与验收报告
```

## 快速启动（推荐，老师检查用）

在包根目录双击 **`启动老师检查版.bat`**。

包内已带 Python 3.11 和构建好的前端 `frontend/dist`，后端会同时托管页面和 API，**不需要安装 Node、npm 或 Vite**。

- 页面：http://127.0.0.1:8000
- 健康检查：http://127.0.0.1:8000/api/health
- Swagger：http://127.0.0.1:8000/docs

启动后浏览器会自动打开；关闭命令行窗口即停止。

## 开发模式（改代码时用）

在包根目录双击 `start.bat`，会启动 Vite 5173 + 后端 8000；需要先按下面的“首次安装”装依赖。

## 首次在新机器做开发

要求：Python 3.11+、Node.js 20.19+ / 22 LTS。

```powershell
# 1. 后端依赖
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# .env 和演示库 sunpath.db 已随包提供，不需要再建表/初始化

# 2. 前端依赖
cd ..\frontend
npm install

# 3. 开发模式启动
cd ..
.\start.bat
```

- 前端：http://127.0.0.1:5173
- 后端：http://127.0.0.1:8000/api/health
- Swagger：http://127.0.0.1:8000/docs

## 演示账号

| 账号 | 密码 | 角色 / 用途 |
|---|---|---|
| `demo@sunpath.cn` | `Sunpath2026!` | 系统管理员 + 考生；运营、审核、内容发布 |
| `campus@sunpath.cn` | `Campus2026!` | 院校管理员（浙江大学）；只能改本校资料 |
| `pending@sunpath.cn` | `Pending2026!` | 考生；带一条待审院校申请和一条待审加分 |

## 检查顺序（详见 docs/演示与检查指南.md）

1. 登录三种账号，看左侧菜单差异；考生访问 `/quality`、`/content-admin` 应 403。
2. 院校账号：pending 的待审申请 → demo 审核通过 → pending 重登变“本校资料”。
3. 成绩导入：下载模板 → 上传含错误行的 CSV → 预览错误 → 确认导入。
4. 加分/专项：pending 已有一条待审 5 分加分 → demo 通过 → 推荐 `policy` 出现加分。
5. 内容发布：demo 发布草稿公告 → 考生公告页出现；下线后消失；章程草稿发布后切版本。
6. 基础流程：画像、数据中心、智能匹配、志愿方案、录取进程、消息、数据质量、留学。
7. 自动化验收：`pytest` 165 项、`vitest` 35 项、`npm run build` 通过。

## 数据说明

- 全部院校、分数、位次、招生计划为模拟/示例数据，不构成真实录取结论。
- 演示库 `backend/sunpath.db` 已包含 60 所院校、120 个专业组和演示账号/内容。
- 如需重置：删除 `backend/sunpath.db`，执行 `python -m app.seed`，再依次执行 `scripts/migrate_rbac.py`、`migrate_d2.py`、`migrate_d3.py`、`migrate_d4.py`、`seed_demo_d5.py`。

## 已知边界

- 成绩导入是单考生多条记录取最后有效行，没有多考生名册批量导入。
- 审核通过后需刷新/重登才会拿到新角色或新状态。
- 招生章程前台只有读取接口，未接院校详情页。
- 身份证实名/短信、官方数据源、外部推送、录取概率模型、MySQL 迁移执行不在本轮范围；见 RTM «D5复核记录»。
- AI 问答依赖免费公共模型通道，约 45 秒限 1 次；演示前可切 GLM-4-Flash 或自备 Key，不影响其他功能。
