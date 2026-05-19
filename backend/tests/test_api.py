"""
Basic tests for Task Tracker API
Run: pytest tests/ -v
"""
from fastapi.testclient import TestClient
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# These tests use a mock DB — swap with real DB fixtures for integration tests
import pytest

def test_health(monkeypatch):
    """Health endpoint always returns ok"""
    # Mock DB so tests don't need a real MySQL
    from unittest.mock import MagicMock, patch
    with patch('mysql.connector.connect') as mock_conn:
        mock_conn.return_value = MagicMock()
        from main import app
        client = TestClient(app)
        res = client.get('/health')
        assert res.status_code == 200
        assert res.json()['status'] == 'ok'

def test_register_and_login(monkeypatch):
    """Register creates user, login returns token"""
    from unittest.mock import MagicMock, patch
    with patch('mysql.connector.connect') as mock_conn:
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = None  # user doesn't exist
        mock_cursor.lastrowid = 1
        mock_conn.return_value.cursor.return_value = mock_cursor

        from main import app
        client = TestClient(app)
        res = client.post('/auth/register', json={"username": "testuser", "password": "pass123"})
        assert res.status_code == 201
        assert 'token' in res.json()

def test_register_duplicate_user():
    """Register with existing username returns 409"""
    from unittest.mock import MagicMock, patch
    with patch('mysql.connector.connect') as mock_conn:
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"id": 1}  # user exists
        mock_conn.return_value.cursor.return_value = mock_cursor

        from main import app
        client = TestClient(app)
        res = client.post('/auth/register', json={"username": "existing", "password": "pass123"})
        assert res.status_code == 409
        assert res.json()['detail'] == 'Username already exists'

def test_login_wrong_password():
    """Login with wrong password returns 401"""
    import bcrypt
    from unittest.mock import MagicMock, patch
    with patch('mysql.connector.connect') as mock_conn:
        hashed = bcrypt.hashpw(b"correctpass", bcrypt.gensalt()).decode()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"id": 1, "username": "u", "password_hash": hashed}
        mock_conn.return_value.cursor.return_value = mock_cursor

        from main import app
        client = TestClient(app)
        res = client.post('/auth/login', json={"username": "u", "password": "wrongpass"})
        assert res.status_code == 401
        assert res.json()['detail'] == 'Wrong password'
