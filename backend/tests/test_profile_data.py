# -*- coding: utf-8 -*-
"""D3 成绩批量导入与加分/专项审核。"""
import secrets
import unittest

try:
    import test_workflow  # noqa: F401  先设置临时 DATABASE_URL，避免污染开发库
except ImportError:
    from tests import test_workflow  # noqa: F401

from fastapi.testclient import TestClient

from app.core.database import engine
from app.core.roles import ROLE_OPERATOR
from app.main import app
from app.models.entities import UserRole
from app.core.database import SessionLocal
from app.seed import seed

PROFILE = {
    'province': '浙江', 'exam_year': 2026, 'score': 628, 'rank': 22580,
    'subjects': ['物理', '化学', '生物'], 'regions': ['浙江', '上海', '江苏'],
    'majors': ['计算机', '电子信息'],
}
CSV_HEADER = '省份,考试年份,总分,位次,选科,意向地区,意向专业\n'


class ProfileDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        engine.dispose()

    def register(self, name='成绩测试'):
        email = f'{secrets.token_hex(6)}@d3.cn'
        response = self.client.post('/api/auth/register',
                                    json={'email': email, 'password': 'D3Test2026!', 'name': name})
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        headers = {'Authorization': f"Bearer {body['access_token']}"}
        self.client.put('/api/auth/profile', headers=headers, json=PROFILE)
        return {'id': body['user']['id'], 'email': email, 'headers': headers}

    def operator(self):
        account = self.register('运营')
        with SessionLocal() as db:
            db.add(UserRole(user_id=account['id'], role_code=ROLE_OPERATOR))
            db.commit()
        return account

    def test_csv_preview_and_commit(self):
        account = self.register()
        content = CSV_HEADER + (
            '浙江,2026,630,21800,物理|化学|生物,浙江|上海,计算机\n'
            '浙江,2027,999,0,物理|物理,火星,计算机\n'
        )
        preview = self.client.post('/api/profile/import/preview', headers=account['headers'],
                                   json={'filename': '成绩.csv', 'content': content})
        self.assertEqual(preview.status_code, 200, preview.text)
        body = preview.json()
        self.assertEqual(body['batch']['total_rows'], 2)
        self.assertEqual(body['batch']['valid_rows'], 1)
        self.assertEqual(body['batch']['invalid_rows'], 1)
        invalid = next(row for row in body['rows'] if row['status'] == 'invalid')
        fields = {error['field'] for error in invalid['errors']}
        self.assertTrue({'score', 'rank', 'subjects'} & fields)
        batch_id = body['batch']['id']

        commit = self.client.post('/api/profile/import/commit', headers=account['headers'],
                                  json={'batch_id': batch_id})
        self.assertEqual(commit.status_code, 200, commit.text)
        self.assertEqual(commit.json()['profile']['score'], 630)
        self.assertEqual(commit.json()['profile']['rank'], 21800)
        self.assertEqual(commit.json()['profile']['province'], '浙江')
        self.assertEqual(commit.json()['profile']['subjects'], ['物理', '化学', '生物'])

        again = self.client.post('/api/profile/import/commit', headers=account['headers'],
                                 json={'batch_id': batch_id})
        self.assertEqual(again.status_code, 409)
        history = self.client.get('/api/profile/import/batches', headers=account['headers']).json()['items']
        self.assertEqual(history[0]['status'], 'committed')

    def test_csv_validation_and_template(self):
        account = self.register()
        template = self.client.get('/api/profile/import/template', headers=account['headers'])
        self.assertEqual(template.status_code, 200)
        self.assertIn('省份', template.text)
        missing = self.client.post('/api/profile/import/preview', headers=account['headers'],
                                   json={'content': '姓名,分数\n张三,600\n'})
        self.assertEqual(missing.status_code, 422)
        empty = self.client.post('/api/profile/import/preview', headers=account['headers'],
                                 json={'content': ''})
        self.assertEqual(empty.status_code, 422)
        other = self.register('别人')
        preview = self.client.post('/api/profile/import/preview', headers=other['headers'],
                                   json={'content': CSV_HEADER + '浙江,2026,620,23000,物理|化学|生物,,\n'})
        other_batch = preview.json()['batch']['id']
        denied = self.client.post('/api/profile/import/commit', headers=account['headers'],
                                  json={'batch_id': other_batch})
        self.assertEqual(denied.status_code, 404)

    def test_bonus_review_approval_and_policy(self):
        candidate = self.register('加分考生')
        operator = self.operator()
        submit = self.client.post('/api/profile/reviews', headers=candidate['headers'],
                                  json={'type': 'bonus', 'bonus_points': 5, 'bonus_type': 'minority'})
        self.assertEqual(submit.status_code, 201, submit.text)
        review_id = submit.json()['id']
        me = self.client.get('/api/auth/me', headers=candidate['headers']).json()
        self.assertEqual(me['profile']['bonus_review_status'], 'pending')
        duplicate = self.client.post('/api/profile/reviews', headers=candidate['headers'],
                                     json={'type': 'bonus', 'bonus_points': 3})
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(self.client.get('/api/ops/profile-reviews', headers=candidate['headers']).status_code, 403)

        listing = self.client.get('/api/ops/profile-reviews', headers=operator['headers'])
        self.assertEqual(listing.status_code, 200)
        self.assertGreaterEqual(len(listing.json()['items']), 1)
        approved = self.client.post(f'/api/ops/profile-reviews/{review_id}/review',
                                    headers=operator['headers'], json={'decision': 'approved'})
        self.assertEqual(approved.status_code, 200, approved.text)
        me = self.client.get('/api/auth/me', headers=candidate['headers']).json()
        self.assertEqual(me['profile']['bonus_review_status'], 'approved')
        self.assertEqual(me['profile']['bonus_points'], 5)

        recommended = self.client.get('/api/recommendations', headers=candidate['headers'])
        self.assertEqual(recommended.status_code, 200, recommended.text)
        policy = recommended.json()['policy']
        self.assertEqual(policy['bonus_points'], 5)
        self.assertIn('位次', policy['rank_source'])
        # 通过后的加分参与位次口径；原始位次仍保留在档案里
        self.assertEqual(me['profile']['rank'], 22580)

    def test_special_review_and_reject(self):
        candidate = self.register('专项考生')
        operator = self.operator()
        submit = self.client.post('/api/profile/reviews', headers=candidate['headers'],
                                  json={'type': 'special', 'special_programs': ['国家专项']})
        self.assertEqual(submit.status_code, 201, submit.text)
        self.assertEqual(self.client.get('/api/auth/me', headers=candidate['headers']).json()['profile']['special_review_status'], 'pending')
        approved = self.client.post(f'/api/ops/profile-reviews/{submit.json()["id"]}/review',
                                    headers=operator['headers'], json={'decision': 'approved'})
        self.assertEqual(approved.status_code, 200)
        me = self.client.get('/api/auth/me', headers=candidate['headers']).json()
        self.assertEqual(me['profile']['special_review_status'], 'approved')
        self.assertEqual(me['profile']['special_programs'], ['国家专项'])
        recommended = self.client.get('/api/recommendations', headers=candidate['headers']).json()
        self.assertEqual(recommended['policy']['special_programs'], ['国家专项'])

        reject_candidate = self.register('驳回考生')
        submit = self.client.post('/api/profile/reviews', headers=reject_candidate['headers'],
                                  json={'type': 'bonus', 'bonus_points': 10, 'bonus_type': 'other'})
        rejected = self.client.post(f'/api/ops/profile-reviews/{submit.json()["id"]}/review',
                                    headers=operator['headers'],
                                    json={'decision': 'rejected', 'note': '材料不足'})
        self.assertEqual(rejected.status_code, 200, rejected.text)
        me = self.client.get('/api/auth/me', headers=reject_candidate['headers']).json()
        self.assertEqual(me['profile']['bonus_review_status'], 'rejected')
        self.assertEqual(me['profile']['bonus_points'], 0)


if __name__ == '__main__':
    unittest.main()
