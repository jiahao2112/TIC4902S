from app.entry_points import ai
from fastapi.testclient import TestClient
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.fixture
def mock_dependencies(monkeypatch):

    mongo_client = MagicMock()
    mongo_client.close = AsyncMock()
    db = MagicMock()

    monkeypatch.setattr(ai, "SECRET_KEY", "test-secret")
    monkeypatch.setattr(ai, "create_client", MagicMock(return_value=mongo_client))
    monkeypatch.setattr(ai, "get_database", MagicMock(return_value=db))
    monkeypatch.setattr(ai, "create_indexes", AsyncMock())

    return mongo_client, db

class TestLifespan:
    def test_lifespan_start(self, mock_dependencies):
        mongo_client, db = mock_dependencies

        with TestClient(ai.app):
            assert ai.app.state.mongo_client is mongo_client
            assert ai.app.state.db is db

    def test_lifespan_stop(self, mock_dependencies):
        mongo_client, db = mock_dependencies

        with TestClient(ai.app):
            pass

        mongo_client.close.assert_awaited_once()