"""Header keys. Hermes writes with X-Agent-Key; the dashboard reads with X-View-Key (optional)."""

import hmac
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.core.config import Settings, get_settings


def _matches(given: str | None, expected: str) -> bool:
    return bool(expected) and given is not None and hmac.compare_digest(given.encode(), expected.encode())


def require_agent_key(
    settings: Annotated[Settings, Depends(get_settings)],
    x_agent_key: Annotated[str | None, Header()] = None,
) -> None:
    if not settings.agent_api_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "AGENT_API_KEY is not configured on the server")
    if not _matches(x_agent_key, settings.agent_api_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or invalid X-Agent-Key")


def require_reader(
    settings: Annotated[Settings, Depends(get_settings)],
    x_view_key: Annotated[str | None, Header()] = None,
    x_agent_key: Annotated[str | None, Header()] = None,
) -> None:
    if not settings.view_api_key:
        return
    if _matches(x_view_key, settings.view_api_key) or _matches(x_agent_key, settings.agent_api_key):
        return
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or invalid X-View-Key")


AgentAuth = Depends(require_agent_key)
ReaderAuth = Depends(require_reader)
