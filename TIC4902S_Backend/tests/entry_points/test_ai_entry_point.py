from app.entry_points import ai
from fastapi.testclient import TestClient
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.fixture
def mock_dependencies(monkeypatch):
    groq_client = MagicMock()
    groq_client.closed = False

    async def close_groq():
        groq_client.closed = True

    groq_client.close = AsyncMock(side_effect=close_groq)

    mongo_client = MagicMock()
    mongo_client.close = AsyncMock()
    db = MagicMock()

    monkeypatch.setattr(ai, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(ai, "SECRET_KEY", "test-secret")
    monkeypatch.setattr(ai, "AsyncGroq", MagicMock(return_value=groq_client))
    monkeypatch.setattr(ai, "create_client", MagicMock(return_value=mongo_client))
    monkeypatch.setattr(ai, "get_database", MagicMock(return_value=db))
    monkeypatch.setattr(ai, "create_indexes", AsyncMock())

    return groq_client, mongo_client, db

class TestLifespan:
    def test_lifespan_start(self, mock_dependencies):
        groq_client, mongo_client, db = mock_dependencies

        with TestClient(ai.app):
            assert ai.app.state.groq_client is groq_client
            assert ai.app.state.mongo_client is mongo_client
            assert ai.app.state.db is db
            assert groq_client.closed is False

    def test_lifespan_stop(self, mock_dependencies):
        groq_client, mongo_client, _ = mock_dependencies

        with TestClient(ai.app):
            pass

        assert groq_client.closed is True
        groq_client.close.assert_awaited_once()
        mongo_client.close.assert_awaited_once()