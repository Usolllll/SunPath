# -*- coding: utf-8 -*-
"""D2 院校招生账号与院校库：申请—审核—绑定、数据隔离、上下架。"""
import secrets
import unittest

try:
    import test_workflow  # noqa: F401  先设置临时 DATABASE_URL，避免污染开发库
except ImportError:
    from tests import test_workflow  # noqa: F401

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal, engine
from app.core.roles import ROLE_CANDIDATE, ROLE_OPERATOR, ROLE_UNIVERSITY
from app.main import app
from app.models.entities import University, UniversityApplication, UserRole
from app.seed import seed


class UniversityAdminTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        engine.dispose()

    def register(self, name='测试用户'):
        email = f'{secrets.token_hex(6)}@uni.cn'
        response = self.client.post('/api/auth/register',
                                    json={'email': email, 'password': 'UniTest2026!', 'name': name})
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        return {'id': body['user']['id'], 'email': email,
                'headers': {'Authorization': f"Bearer {body['access_token']}"}}

    def grant(self, user_id, code):
        with SessionLocal() as db:
            db.add(UserRole(user_id=user_id, role_code=code))
            db.commit()

    def operator(self):
        account = self.register('运营')
        self.grant(account['id'], ROLE_OPERATOR)
        return account

    def university_id(self, name='浙江大学'):
        with SessionLocal() as db:
            row = db.scalar(select(University).where(University.name == name))
            return row.id

    def apply(self, account, university_id, license_no='ZJ-TEST-001'):
        return self.client.post('/api/university-applications', headers=account['headers'],
                                json={'university_id': university_id, 'license_no': license_no,
                                      'contact_name': '招生办', 'contact_phone': '0571-88880000'})

    def test_apply_review_bind_and_isolation(self):
        candidate = self.register('考生甲')
        operator = self.operator()
        uid = self.university_id()
        response = self.apply(candidate, uid)
        self.assertEqual(response.status_code, 201, response.text)
        application = response.json()
        self.assertEqual(application['status'], 'pending')
        application_id = application['id']

        mine = self.client.get('/api/university-applications/mine', headers=candidate['headers'])
        self.assertEqual(mine.status_code, 200)
        self.assertEqual(mine.json()['items'][0]['status'], 'pending')
        self.assertEqual(self.apply(candidate, uid).status_code, 409)
        self.assertEqual(self.client.get('/api/ops/universities', headers=candidate['headers']).status_code, 403)

        listing = self.client.get('/api/ops/university-applications', headers=operator['headers'])
        self.assertEqual(listing.status_code, 200)
        self.assertGreaterEqual(listing.json()['total'], 1)

        reviewed = self.client.post(f'/api/ops/university-applications/{application_id}/review',
                                    headers=operator['headers'],
                                    json={'decision': 'approved', 'note': '资质齐全'})
        self.assertEqual(reviewed.status_code, 200, reviewed.text)
        self.assertEqual(reviewed.json()['status'], 'approved')

        me = self.client.get('/api/auth/me', headers=candidate['headers']).json()
        self.assertIn(ROLE_UNIVERSITY, me['roles'])
        self.assertNotIn(ROLE_CANDIDATE, me['roles'])
        self.assertEqual(me['university_id'], uid)

        with SessionLocal() as db:
            university = db.get(University, uid)
            self.assertEqual(university.owner_user_id, candidate['id'])

        # 已绑定后不能再次申请
        self.assertEqual(self.apply(candidate, uid).status_code, 409)
        # 院校管理员不能访问运营接口
        self.assertEqual(self.client.get('/api/ops/universities', headers=candidate['headers']).status_code, 403)

        # 本校资料：可以改，字段只允许 description / official_url
        profile = self.client.get('/api/university/profile', headers=candidate['headers'])
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.json()['id'], uid)
        updated = self.client.put('/api/university/profile', headers=candidate['headers'],
                                  json={'description': '本校招生说明（测试）', 'official_url': 'https://example.edu.cn'})
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()['description'], '本校招生说明（测试）')

    def test_second_applicant_same_university_rejected(self):
        first = self.register('院校甲')
        second = self.register('院校乙')
        operator = self.operator()
        uid = self.university_id('上海交通大学')
        first_app = self.apply(first, uid, 'SH-TEST-001').json()
        second_app = self.apply(second, uid, 'SH-TEST-002').json()
        r1 = self.client.post(f'/api/ops/university-applications/{first_app["id"]}/review',
                              headers=operator['headers'], json={'decision': 'approved'})
        self.assertEqual(r1.status_code, 200)
        r2 = self.client.post(f'/api/ops/university-applications/{second_app["id"]}/review',
                              headers=operator['headers'], json={'decision': 'approved'})
        self.assertEqual(r2.status_code, 409)
        with SessionLocal() as db:
            row = db.get(UniversityApplication, second_app['id'])
            self.assertEqual(row.status, 'pending')

    def test_ops_university_crud_and_catalog_visibility(self):
        operator = self.operator()
        candidate = self.register('浏览考生')
        name = f'测试大学{secrets.token_hex(2)}'
        created = self.client.post('/api/ops/universities', headers=operator['headers'],
                                   json={'name': name, 'city': '杭州', 'region': '浙江',
                                         'level': '省重点', 'category': '综合类',
                                         'description': 'D2 测试院校'})
        self.assertEqual(created.status_code, 201, created.text)
        university = created.json()
        self.assertEqual(university['status'], 'published')
        self.assertEqual(university['owner_email'], None)

        self.assertEqual(self.client.post('/api/ops/universities', headers=candidate['headers'],
                                          json={'name': name, 'city': '杭州', 'region': '浙江'}).status_code, 403)
        duplicate = self.client.post('/api/ops/universities', headers=operator['headers'],
                                     json={'name': name, 'city': '杭州', 'region': '浙江'})
        self.assertEqual(duplicate.status_code, 409)

        patched = self.client.put(f'/api/ops/universities/{university["id"]}', headers=operator['headers'],
                                  json={'description': '更新后的简介', 'status': 'offline'})
        self.assertEqual(patched.status_code, 200, patched.text)
        self.assertEqual(patched.json()['status'], 'offline')
        self.assertEqual(patched.json()['description'], '更新后的简介')

        # 下线院校不在申请下拉里
        options = self.client.get('/api/universities/options', headers=candidate['headers']).json()['items']
        self.assertNotIn(university['id'], [item['id'] for item in options])

        # 把已有院校临时下线，catalog 不再返回它的专业组
        target = self.university_id('浙江大学')
        with SessionLocal() as db:
            row = db.get(University, target)
            row.status = 'offline'
            db.commit()
        try:
            catalog = self.client.get('/api/catalog', headers=candidate['headers']).json()
            names = {item['university']['name'] for item in catalog['items']}
            self.assertNotIn('浙江大学', names)
        finally:
            with SessionLocal() as db:
                row = db.get(University, target)
                row.status = 'published'
                db.commit()

    def test_application_validation(self):
        candidate = self.register('校验考生')
        self.assertEqual(self.client.post('/api/university-applications', headers=candidate['headers'],
                                          json={'university_id': 999999, 'license_no': 'X-001',
                                                'contact_name': '招生办', 'contact_phone': '123456'}).status_code, 404)
        self.assertEqual(self.client.post('/api/ops/universities', headers=candidate['headers'],
                                          json={'name': 'X', 'city': '杭州', 'region': '火星'}).status_code, 403)
        operator = self.operator()
        self.assertEqual(self.client.post('/api/ops/universities', headers=operator['headers'],
                                          json={'name': '测试大学X', 'city': '杭州', 'region': '火星'}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
