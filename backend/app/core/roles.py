# -*- coding: utf-8 -*-
"""角色定义与权限常量。

四类角色是本期 RBAC 的目标模型；历史 ADMIN_EMAILS 白名单仍作为管理员兜底，
避免已有测试和部署配置失效。
"""

ROLE_CANDIDATE = 'candidate'
ROLE_UNIVERSITY = 'university'
ROLE_OPERATOR = 'operator'
ROLE_ADMIN = 'admin'

ROLE_DEFS = [
    (ROLE_CANDIDATE, '考生', '考生账号：档案、推荐、方案与录取进程'),
    (ROLE_UNIVERSITY, '院校管理员', '院校招生账号：仅维护本校信息与发布内容'),
    (ROLE_OPERATOR, '运营', '平台运营：内容发布、数据质量与运营报表'),
    (ROLE_ADMIN, '系统管理员', '系统配置、权限审计与全站数据'),
]

ROLE_CODES = [code for code, _, _ in ROLE_DEFS]
ROLE_LABELS = {code: label for code, label, _ in ROLE_DEFS}


def normalize_role(code: str | None) -> str | None:
    value = (code or '').strip().lower()
    return value if value in ROLE_CODES else None


def role_label(code: str) -> str:
    return ROLE_LABELS.get(code, code)
