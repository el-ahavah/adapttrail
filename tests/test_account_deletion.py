import unittest
from app import database
from test_drafts import DraftTests


class AccountDeletionTests(DraftTests):
    def test_account_deletion_requires_password_username_and_csrf(self):
        page = self.client.get('/account/delete')
        self.assertEqual(page.status_code, 200)
        self.assertIn(b'Permanently delete my account', page.data)
        invalid = [
            dict(password='wrong-password', confirm_username='alice', csrf_token=self.token),
            dict(password='long-password-123', confirm_username='not-alice', csrf_token=self.token),
            dict(password='long-password-123', confirm_username='alice'),
        ]
        for data in invalid:
            self.assertEqual(self.client.post('/account/delete', data=data).status_code, 400)
            self.assertEqual(self.client.get('/drafts').status_code, 200)
        connection = database()
        try:
            self.assertEqual(connection.execute('SELECT COUNT(*) FROM users').fetchone()[0], 1)
        finally:
            connection.close()

    def test_account_deletion_removes_owned_and_public_data_atomically(self):
        self.client.post('/drafts/new', data=self.data)
        # Create a linked assessment and task/progress records.
        from assessment import FIELDS
        answers = {key: 'unknown' for key in FIELDS}
        answers.update(csrf_token=self.token, approach='rainwater', country='Nigeria',
                       region='', crop='', resources='')
        self.client.post('/drafts/1/assess', data=answers)
        self.client.post('/drafts/1/tasks', data=dict(csrf_token=self.token, title='Private checklist item'))
        self.client.post('/drafts/1/progress', data=dict(
            csrf_token=self.token, entry_date='2026-01-01',
            observation='Private field observation', measurement='0',
            unit='litres', metric='Water used', period='One week',
            entry_type='observation'))
        published = self.client.post('/drafts/1/publish', data=dict(
            csrf_token=self.token, title='Public learning story', country='Nigeria',
            problem='Water access', action='Track water', outcome='',
            lessons='Shared learning', intent='publish', consent='yes'))
        self.assertIn(published.status_code, (302, 303))
        self.assertIn(b'Public learning story', self.client.get('/discover').data)
        response = self.client.post('/account/delete', data=dict(
            csrf_token=self.token, password='long-password-123', confirm_username='alice'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Account deleted', response.data)
        self.assertEqual(self.client.get('/drafts').status_code, 302)
        self.assertEqual(self.client.get('/account/delete').status_code, 302)
        self.assertNotIn(b'Public learning story', self.client.get('/discover').data)
        connection = database()
        try:
            for table in ('users', 'drafts', 'assessments', 'progress_entries',
                          'project_tasks', 'publications', 'story_reports', 'adaptations'):
                self.assertEqual(connection.execute('SELECT COUNT(*) FROM ' + table).fetchone()[0], 0, table)
        finally:
            connection.close()

    def test_account_deletion_does_not_delete_another_users_records(self):
        self.client.post('/drafts/new', data=self.data)
        bob = self.client.__class__() if False else None
        from app import app
        bob = app.test_client()
        bob.get('/register')
        with bob.session_transaction() as saved:
            token = saved['csrf_token']
        bob.post('/register', data=dict(csrf_token=token, username='bob',
                 password='another-password-123', confirmation='another-password-123'))
        bob.post('/login', data=dict(csrf_token=token, username='bob',
                 password='another-password-123'))
        bob.get('/drafts/new')
        with bob.session_transaction() as saved:
            bob_token = saved['csrf_token']
        bob.post('/drafts/new', data=dict(csrf_token=bob_token, title='Bob private project',
                 country='Nigeria', problem='A separate problem', approach='Observe',
                 conditions='', source_id=''))
        self.client.post('/account/delete', data=dict(
            csrf_token=self.token, password='long-password-123', confirm_username='alice'))
        self.assertEqual(bob.get('/drafts').status_code, 200)
        self.assertIn(b'Bob private project', bob.get('/drafts').data)
        connection = database()
        try:
            self.assertEqual(connection.execute('SELECT COUNT(*) FROM users').fetchone()[0], 1)
            self.assertEqual(connection.execute('SELECT COUNT(*) FROM drafts').fetchone()[0], 1)
        finally:
            connection.close()
