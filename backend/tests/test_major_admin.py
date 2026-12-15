# -*- coding: utf-8 -*-
"""D6 专业目录维护：CRUD、版本递增、公开只读、权限与校验。"""
import secrets
import unittest

try:
    import test_workflow  # noqa: F401  先设置临时 DATABASE_URL，避免污染开发库
except ImportError:
    from tests import test_workflow  # noqa: F401

from fastapi.testclient import TestClient

from app.core.database import SessionLocal, engine
from app.core.roles import ROLE_OPERATOR
from app.main import app
from app.models.entities import UserRole
from app.seed import seed

BODY = {
    'name': '数据科学与大数据技术',
    'code': '080910T',
    'category': '工学',
    'major_class': '计算机类',
    'study_what': '统计、编程与数据系统',
    'fit_for': '喜欢数据和编程的考生',
    'hard_where': '数学与编程要求较高',
    'career_where': '数据分析、算法、平台开发',
    'riasec_main': ['I', 'C'],
    'riasec_secondary': ['R'],
    'source': '项目自撰摘要',
    'as_of': '2026-12',
    'status': 'draft',
}


class MajorAdminTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        engine.dispose()

    def register(self, name='目录测试'):
        email = f'{secrets.token_hex(6)}@d6.cn'
        response = self.client.post('/api/auth/register',
                                    json={'email': email, 'password': 'D6Test2026!', 'name': name})
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        return {'id': body['user']['id'], 'headers': {'Authorization': f"Bearer {body['access_token']}"}}

    def operator(self):
        account = self.register('运营')
        with SessionLocal() as db:
            db.add(UserRole(user_id=account['id'], role_code=ROLE_OPERATOR))
            db.commit()
        return account

    def test_crud_version_and_public_visibility(self):
        candidate = self.register('考生')
        operator = self.operator()
        self.assertEqual(self.client.get('/api/ops/majors', headers=candidate['headers']).status_code, 403)
        self.assertEqual(self.client.get('/api/ops/majors', headers=operator['headers']).status_code, 200)

        created = self.client.post('/api/ops/majors', headers=operator['headers'], json=BODY)
        self.assertEqual(created.status_code, 201, created.text)
        card = created.json()
        self.assertEqual(card['status'], 'draft')
        self.assertEqual(card['version'], 1)

        # 草稿不在公开列表，也打不开详情
        public = self.client.get('/api/majors', headers=candidate['headers']).json()
        self.assertNotIn(BODY['name'], {item['name'] for item in public['items']})
        self.assertEqual(self.client.get(f"/api/majors/{BODY['name']}",
                                         headers=candidate['headers']).status_code, 404)

        updated = self.client.put(f"/api/ops/majors/{card['id']}", headers=operator['headers'],
                                  json={'status': 'published', 'study_what': '统计、编程与数据系统工程'})
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()['status'], 'published')
        self.assertEqual(updated.json()['version'], 2)

        public = self.client.get('/api/majors', headers=candidate['headers']).json()
        self.assertIn(BODY['name'], {item['name'] for item in public['items']})
        detail = self.client.get(f"/api/majors/{BODY['name']}", headers=candidate['headers'])
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()['version'], 2)
        self.assertEqual(detail.json()['study_what'], '统计、编程与数据系统工程')

        # 下线后前台隐藏
        offline = self.client.put(f"/api/ops/majors/{card['id']}", headers=operator['headers'],
                                  json={'status': 'offline'})
        self.assertEqual(offline.status_code, 200)
        self.assertEqual(offline.json()['version'], 3)
        self.assertEqual(self.client.get(f"/api/majors/{BODY['name']}",
                                         headers=candidate['headers']).status_code, 404)

    def test_duplicate_and_validation(self):
        operator = self.operator()
        first = self.client.post('/api/ops/majors', headers=operator['headers'], json=BODY)
        self.assertIn(first.status_code, (201, 409))
        duplicate = self.client.post('/api/ops/majors', headers=operator['headers'], json=BODY)
        self.assertEqual(duplicate.status_code, 409)
        bad = self.client.post('/api/ops/majors', headers=operator['headers'],
                               json={**BODY, 'name': '缺字段专业', 'study_what': ''})
        self.assertEqual(bad.status_code, 422)
        bad_status = self.client.put(f"/api/ops/majors/{first.json().get('id', 0)}",
                                     headers=operator['headers'], json={'status': 'unknown'})
        self.assertEqual(bad_status.status_code, 422)

    def test_update_not_found(self):
        operator = self.operator()
        self.assertEqual(self.client.put('/api/ops/majors/999999', headers=operator['headers'],
                                         json={'status': 'published'}).status_code, 404)


if __name__ == '__main__':
    unittest.main()
