# -*- coding: utf-8 -*-
"""D4 内容发布：公告草稿/发布/下线，招生章程版本。"""
import json
import secrets
import unittest
from pathlib import Path

try:
    import test_workflow  # noqa: F401  先设置临时 DATABASE_URL，避免污染开发库
except ImportError:
    from tests import test_workflow  # noqa: F401

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal, engine
from app.core.roles import ROLE_OPERATOR
from app.main import app
from app.models.entities import University, UserRole
from app.seed import seed

BACKEND_DIR = Path(__file__).resolve().parents[1]
STATIC_NOTICES = json.loads((BACKEND_DIR / 'app' / 'data' / 'announcements.json').read_text(encoding='utf-8'))['items']


class ContentAdminTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        engine.dispose()

    def register(self, name='内容测试'):
        email = f'{secrets.token_hex(6)}@d4.cn'
        response = self.client.post('/api/auth/register',
                                    json={'email': email, 'password': 'D4Test2026!', 'name': name})
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        return {'id': body['user']['id'], 'headers': {'Authorization': f"Bearer {body['access_token']}"}}

    def operator(self):
        account = self.register('运营')
        with SessionLocal() as db:
            db.add(UserRole(user_id=account['id'], role_code=ROLE_OPERATOR))
            db.commit()
        return account

    def notice_total(self, account):
        return self.client.get('/api/notices', headers=account['headers']).json()['total']

    def test_announcement_draft_publish_offline(self):
        candidate = self.register('考生')
        operator = self.operator()
        base_total = self.notice_total(candidate)
        self.assertEqual(base_total, len(STATIC_NOTICES))
        self.assertEqual(self.client.get('/api/ops/announcements', headers=candidate['headers']).status_code, 403)

        title = f'D4 测试公告 {secrets.token_hex(3)}'
        created = self.client.post('/api/ops/announcements', headers=operator['headers'], json={
            'category': '政策公告', 'title': title, 'summary': '内容发布测试摘要',
            'source': '测试来源', 'source_url': 'https://example.edu.cn/notice',
            'tags': ['测试'], 'publish_date': '2099-01-01', 'status': 'draft'})
        self.assertEqual(created.status_code, 201, created.text)
        notice_id = created.json()['id']
        try:
            self.assertEqual(self.notice_total(candidate), base_total)
            listed = self.client.get('/api/ops/announcements', headers=operator['headers']).json()['items']
            self.assertIn(notice_id, [item['id'] for item in listed])

            published = self.client.put(f'/api/ops/announcements/{notice_id}',
                                        headers=operator['headers'], json={'status': 'published'})
            self.assertEqual(published.status_code, 200, published.text)
            self.assertEqual(published.json()['status'], 'published')
            self.assertIsNotNone(published.json()['published_at'])
            listing = self.client.get('/api/notices', headers=candidate['headers']).json()
            self.assertEqual(listing['total'], base_total + 1)
            self.assertEqual(listing['items'][0]['title'], title)
            detail = self.client.get(f'/api/notices/{notice_id}', headers=candidate['headers'])
            self.assertEqual(detail.status_code, 200)
            self.assertEqual(detail.json()['title'], title)

            offline = self.client.put(f'/api/ops/announcements/{notice_id}',
                                      headers=operator['headers'], json={'status': 'offline'})
            self.assertEqual(offline.status_code, 200)
            self.assertEqual(self.notice_total(candidate), base_total)
            self.assertEqual(self.client.get(f'/api/notices/{notice_id}', headers=candidate['headers']).status_code, 404)
        finally:
            self.client.put(f'/api/ops/announcements/{notice_id}', headers=operator['headers'],
                            json={'status': 'offline'})

    def test_charter_version_publish(self):
        candidate = self.register('章程考生')
        operator = self.operator()
        with SessionLocal() as db:
            university = db.scalar(select(University).order_by(University.id))
            university_id = university.id
        title1 = f'D4 章程 v1 {secrets.token_hex(2)}'
        created = self.client.post('/api/ops/charters', headers=operator['headers'], json={
            'university_id': university_id, 'year': 2026, 'title': title1,
            'content': '第一版章程正文', 'status': 'draft'})
        self.assertEqual(created.status_code, 201, created.text)
        charter1 = created.json()['id']
        self.assertEqual(self.client.get(f'/api/charters/{university_id}?year=2026',
                                         headers=candidate['headers']).status_code, 404)
        self.assertEqual(self.client.post('/api/ops/charters', headers=candidate['headers'], json={
            'university_id': university_id, 'year': 2026, 'title': 'x'}).status_code, 403)

        published1 = self.client.put(f'/api/ops/charters/{charter1}',
                                     headers=operator['headers'], json={'status': 'published'})
        self.assertEqual(published1.status_code, 200)
        current = self.client.get(f'/api/charters/{university_id}?year=2026', headers=candidate['headers'])
        self.assertEqual(current.status_code, 200)
        self.assertEqual(current.json()['title'], title1)

        title2 = f'D4 章程 v2 {secrets.token_hex(2)}'
        draft2 = self.client.post('/api/ops/charters', headers=operator['headers'], json={
            'university_id': university_id, 'year': 2026, 'title': title2,
            'content': '第二版章程正文', 'status': 'draft'})
        self.assertEqual(draft2.status_code, 201)
        still = self.client.get(f'/api/charters/{university_id}?year=2026', headers=candidate['headers'])
        self.assertEqual(still.json()['title'], title1)
        published2 = self.client.put(f'/api/ops/charters/{draft2.json()["id"]}',
                                     headers=operator['headers'], json={'status': 'published'})
        self.assertEqual(published2.status_code, 200)
        newer = self.client.get(f'/api/charters/{university_id}?year=2026', headers=candidate['headers'])
        self.assertEqual(newer.json()['title'], title2)

    def test_validation(self):
        operator = self.operator()
        bad_date = self.client.post('/api/ops/announcements', headers=operator['headers'], json={
            'category': '政策公告', 'title': '日期错误', 'summary': 'x',
            'publish_date': '2026/01/01', 'status': 'draft'})
        self.assertEqual(bad_date.status_code, 422)
        bad_charter = self.client.post('/api/ops/charters', headers=operator['headers'], json={
            'university_id': 999999, 'year': 2026, 'title': '不存在院校'})
        self.assertEqual(bad_charter.status_code, 404)


if __name__ == '__main__':
    unittest.main()
