"""Tests for NintendoAuth.access_token_expired."""

from datetime import datetime, timedelta
from unittest.mock import MagicMock

from pynintendoauth import NintendoAuth
from pynintendoauth.const import ACCESS_TOKEN_EXPIRY_BUFFER_MINUTES


def _build_auth() -> NintendoAuth:
    return NintendoAuth(
        client_id="test-client",
        scopes=["test-scope"],
        redirect_url="https://example.invalid/redirect",
        session_token="test-session-token",
        client_session=MagicMock(),
    )


def test_not_expired_when_outside_buffer():
    auth = _build_auth()
    auth._at_expiry = datetime.now() + timedelta(
        minutes=ACCESS_TOKEN_EXPIRY_BUFFER_MINUTES + 1
    )

    assert auth.access_token_expired is False


def test_expired_when_inside_buffer():
    auth = _build_auth()
    auth._at_expiry = datetime.now() + timedelta(
        minutes=ACCESS_TOKEN_EXPIRY_BUFFER_MINUTES - 1
    )

    assert auth.access_token_expired is True


def test_expired_when_already_past():
    auth = _build_auth()
    auth._at_expiry = datetime.now() - timedelta(minutes=1)

    assert auth.access_token_expired is True
