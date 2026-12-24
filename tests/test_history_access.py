"""Проверка DELETE /history без доступа к реальным данным."""

from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth.security import create_access_token
from app.db.session import get_db
from app.main import app


@pytest.mark.parametrize("case", ["missing", "invalid", "expired"])
def test_delete_history_requires_valid_token(case, monkeypatch):
    headers = {}
    if case == "invalid":
        headers["Authorization"] = "Bearer invalid-token"
    elif case == "expired":
        monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "-1")
        token = create_access_token(user_id=1, is_admin=True)
        headers["Authorization"] = f"Bearer {token}"

    db = Mock(spec=Session)
    with patch.dict(app.dependency_overrides, {get_db: lambda: db}):
        with TestClient(app) as client:
            response = client.delete("/history", headers=headers)

    assert response.status_code == 401
    db.execute.assert_not_called()
    db.commit.assert_not_called()
