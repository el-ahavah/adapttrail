import unittest
from unittest.mock import Mock, patch
from app import app

class HealthEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_health_returns_ok_when_database_is_reachable(self):
        connection = Mock()
        with patch('app.database', return_value=connection):
            response = self.client.get('/health')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {'status': 'ok'})
        connection.execute.assert_called_once_with('SELECT 1 FROM users LIMIT 1')
        connection.close.assert_called_once()

    def test_health_returns_generic_503_when_query_fails(self):
        connection = Mock()
        connection.execute.side_effect = RuntimeError('private database detail')
        with patch('app.database', return_value=connection):
            response = self.client.get('/health')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json(), {'status': 'unavailable'})
        self.assertNotIn(b'private database detail', response.data)
        connection.close.assert_called_once()

    def test_health_returns_503_when_connection_cannot_open(self):
        with patch('app.database', side_effect=RuntimeError('private connection detail')):
            response = self.client.get('/health')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json(), {'status': 'unavailable'})
        self.assertNotIn(b'private connection detail', response.data)

if __name__ == '__main__':
    unittest.main()
