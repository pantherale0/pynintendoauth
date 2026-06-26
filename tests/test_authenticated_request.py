"""Tests for NintendoAuth.async_authenticated_request reactive 401 handling."""

import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from pynintendoauth import NintendoAuth
from pynintendoauth.exceptions import InvalidAccessTokenException


def _build_auth() -> NintendoAuth:
    """Build an authenticator with a valid (non-expired) access token and no network."""
    auth = NintendoAuth(
        client_id="test-client",
        scopes=["test-scope"],
        redirect_url="https://example.invalid/redirect",
        session_token="test-session-token",
        client_session=MagicMock(),
    )
    # Pretend we already have a fresh, non-expired access token.
    auth._at_expiry = datetime.now() + timedelta(hours=1)
    auth._id_token = "test-id-token"
    return auth


def _response(status: int) -> MagicMock:
    """Build a fake aiohttp response that exposes a status and an awaitable read()."""
    response = MagicMock()
    response.status = status
    response.read = AsyncMock()
    return response


def test_retries_once_and_refreshes_on_transient_401():
    """A 401 that recovers after a refresh returns the retried 200 response."""
    auth = _build_auth()
    auth._perform_refresh = AsyncMock()
    auth.client_session.request = AsyncMock(
        side_effect=[_response(401), _response(200)]
    )

    result = asyncio.run(
        auth.async_authenticated_request("GET", "https://example.invalid/api", {})
    )

    assert result.status == 200
    assert auth._perform_refresh.await_count == 1
    assert auth.client_session.request.await_count == 2


def test_does_not_refresh_or_retry_on_success():
    """A first-try 200 must not trigger a refresh or a second request."""
    auth = _build_auth()
    auth._perform_refresh = AsyncMock()
    auth.client_session.request = AsyncMock(side_effect=[_response(200)])

    result = asyncio.run(
        auth.async_authenticated_request("GET", "https://example.invalid/api", {})
    )

    assert result.status == 200
    assert auth._perform_refresh.await_count == 0
    assert auth.client_session.request.await_count == 1


def test_raises_on_persistent_401_without_third_attempt():
    """A 401 that survives a refresh raises InvalidAccessTokenException, no third try."""
    auth = _build_auth()
    auth._perform_refresh = AsyncMock()
    auth.client_session.request = AsyncMock(
        side_effect=[_response(401), _response(401)]
    )

    with pytest.raises(InvalidAccessTokenException):
        asyncio.run(
            auth.async_authenticated_request("GET", "https://example.invalid/api", {})
        )

    assert auth._perform_refresh.await_count == 1
    assert auth.client_session.request.await_count == 2
