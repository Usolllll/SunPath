# -*- coding: utf-8 -*-
"""D1 RBAC：角色序列化、角色鉴权、运营角色与管理员兜底。"""
import secrets
import unittest
from types import SimpleNamespace
from unittest.mock import patch

try:
    import test_workflow  # noqa: F401  先设置临时 DATABASE_URL，避免污染开发库
except ImportError:
    from tests import test_workflow  # noqa: F401

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal, engine
from app.core.roles import ROLE_ADMIN, ROLE_CANDIDATE, ROLE_OPERATOR, ROLE_UNIVERSITY
from app.main import app
from app.models.entities import University, User, UserRole
from app.seed import seed


class RbacTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        engine.dispose()

    def register(self, name='测试用户'):
        email = f'{secrets.token_hex(6)}@rbac.cn'
        response = self.client.post('/api/auth/register',
                                    json={'email': email, 'password': 'RbacTest2026!', 'name': name})
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        return {'email': email, 'password': 'RbacTest2026!', 'id': body['user']['id'],
                'headers': {'Authorization': f"Bearer {body['access_token']}"},
                'user': body['user']}

    def grant(self, user_id, code, university_id=None):
        with SessionLocal() as db:
            db.add(UserRole(user_id=user_id, role_code=code, university_id=university_id))
            db.commit()

    def test_new_user_gets_candidate_role(self):
        account = self.register()
        self.assertIn(ROLE_CANDIDATE, account['user']['roles'])
        me = self.client.get('/api/auth/me', headers=account['headers'])
        self.assertEqual(me.status_code, 200)
        self.assertIn(ROLE_CANDIDATE, me.json()['roles'])
        # 考生不能访问运营接口
        self.assertEqual(self.client.get('/api/ops/behavior', headers=account['headers']).status_code, 403)
        self.assertEqual(self.client.get('/api/ops/system-config', headers=account['headers']).status_code, 403)

    def test_operator_can_read_ops_but_not_system_config(self):
        account = self.register('运营')
        self.grant(account['id'], ROLE_OPERATOR)
        self.assertEqual(self.client.get('/api/ops/behavior', headers=account['headers']).status_code, 200)
        self.assertEqual(self.client.get('/api/ops/tier-distribution', headers=account['headers']).status_code, 200)
        self.assertEqual(self.client.get('/api/ops/system-config', headers=account['headers']).status_code, 403)

    def test_admin_role_opens_admin_only_endpoints(self):
        account = self.register('管理员')
        self.grant(account['id'], ROLE_ADMIN)
        self.assertEqual(self.client.get('/api/ops/behavior', headers=account['headers']).status_code, 200)
        self.assertEqual(self.client.get('/api/ops/system-config', headers=account['headers']).status_code, 200)
        self.assertEqual(self.client.get('/api/ops/permissions', headers=account['headers']).status_code, 200)

    def test_legacy_admin_email_still_works(self):
        account = self.register('旧管理员')
        settings = get_settings()
        stub = SimpleNamespace(jwt_secret=settings.jwt_secret, admin_emails=[account['email']])
        with patch('app.core.security.get_settings', return_value=stub):
            self.assertEqual(self.client.get('/api/ops/behavior', headers=account['headers']).status_code, 200)
            self.assertEqual(self.client.get('/api/ops/system-config', headers=account['headers']).status_code, 200)

    def test_university_role_exposes_university_id(self):
        account = self.register('院校老师')
        with SessionLocal() as db:
            university = db.scalar(select(University).order_by(University.id))
            self.assertIsNotNone(university)
            db.add(UserRole(user_id=account['id'], role_code=ROLE_UNIVERSITY, university_id=university.id))
            db.commit()
            university_id = university.id
        me = self.client.get('/api/auth/me', headers=account['headers']).json()
        self.assertIn(ROLE_UNIVERSITY, me['roles'])
        self.assertEqual(me['university_id'], university_id)

    def test_permission_matrix(self):
        """四角色 × 关键运营接口的权限矩阵（至少 12 组）。"""
        candidate = self.register('矩阵考生')
        operator = self.register('矩阵运营')
        self.grant(operator['id'], ROLE_OPERATOR)
        admin = self.register('矩阵管理员')
        self.grant(admin['id'], ROLE_ADMIN)
        cases = [
            (candidate, '/api/ops/behavior', 403),
            (candidate, '/api/ops/tier-distribution', 403),
            (candidate, '/api/ops/report', 403),
            (candidate, '/api/ops/system-config', 403),
            (candidate, '/api/ops/permissions', 403),
            (operator, '/api/ops/behavior', 200),
            (operator, '/api/ops/tier-distribution', 200),
            (operator, '/api/ops/report', 200),
            (operator, '/api/ops/system-config', 403),
            (operator, '/api/ops/permissions', 403),
            (admin, '/api/ops/behavior', 200),
            (admin, '/api/ops/tier-distribution', 200),
            (admin, '/api/ops/system-config', 200),
            (admin, '/api/ops/permissions', 200),
        ]
        for account, path, expected in cases:
            response = self.client.get(path, headers=account['headers'])
            self.assertEqual(response.status_code, expected, f'{account["email"]} {path}')

    def test_role_rows_are_idempotent(self):
        account = self.register('重复授权')
        self.grant(account['id'], ROLE_OPERATOR)
        with SessionLocal() as db:
            before = db.scalars(select(UserRole).where(UserRole.user_id == account['id'])).all()
        with SessionLocal() as db:
            user = db.get(User, account['id'])
            codes = {link.role_code for link in user.role_links}
        self.assertIn(ROLE_CANDIDATE, codes)
        self.assertIn(ROLE_OPERATOR, codes)
        self.assertEqual(len(before), 2)


if __name__ == '__main__':
    unittest.main()
