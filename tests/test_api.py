"""
Tests for API endpoints.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from uuid import uuid4
from datetime import datetime

from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Create a test client with mocked DB."""
    with patch("api.main.engine") as mock_engine:
        mock_conn = AsyncMock()
        mock_engine.begin = MagicMock(return_value=mock_conn)
        mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_conn.__aexit__ = AsyncMock(return_value=False)
        mock_conn.run_sync = AsyncMock()

        from api.main import app
        return TestClient(app)


def test_health_endpoint(client):
    """Health check should return 200 with status ok."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "xau-intelligence"


def test_webhook_unauthorized(client):
    """Webhook should reject requests with wrong secret."""
    response = client.post(
        "/api/v1/webhook/tv",
        json={
            "alert_type": "OB_touch",
            "alert_price": 3310.0,
            "current_price": 3311.0,
        },
        headers={"X-TV-Secret": "wrong_secret"},
    )
    assert response.status_code == 401


def test_signals_list(client):
    """Signals list endpoint should return 200."""
    with patch("api.routes.signals.crud") as mock_crud:
        mock_crud.get_signals = AsyncMock(return_value=[])

        # Need to mock the DB dependency
        from db.session import get_db
        mock_db = AsyncMock()

        async def override_get_db():
            yield mock_db

        from api.main import app
        app.dependency_overrides[get_db] = override_get_db

        response = client.get("/api/v1/signals")
        assert response.status_code == 200

        app.dependency_overrides.clear()
