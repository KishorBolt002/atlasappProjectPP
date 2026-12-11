"""The sessions this app's backend presents to the apps and agents it calls.

A call to a connected app or agent acts as the person this app is serving, so
the called runtime applies that person's own role. This app holds no key
another app or agent accepts: the person's sign-in issued a session for every
app and agent this app may call for them, and each request this app serves
carries those sessions. Sandbox and Production services take the target's
session from them and send them on with the call, so the target finds the
sessions for its own calls. A request an automation sends carries the
automation's delegation instead, which a call to a connected app forwards once
it covers that app, so the app acts as the person the automation runs as. In a
workspace the platform stages the builder's session for each connected app and
agent.
"""

import os
from collections.abc import AsyncGenerator, Generator
from pathlib import Path
from typing import Literal

import httpx
import jwt
from agent_sdk.automation_auth import AUTOMATION_GRANT_HEADER, authorize_automation
from agent_sdk.user_sessions import (
    TARGET_SESSIONS_HEADER,
    current_automation_grant,
    current_user_session,
    target_session_headers,
)

USER_SESSION_HEADER = "X-Atlas-User-Session"
# A phone caller's session names the call, not a person a called runtime knows.
CALLER_SUBJECT_PREFIX = "caller:"
# nosemgrep: workspace.static.semgrep-rules.backend.no-workspace-prefix-paths
STAGED_APP_SESSIONS = Path("/workspace/work/connected-app-sessions")
# nosemgrep: workspace.static.semgrep-rules.backend.no-workspace-prefix-paths
STAGED_AGENT_SESSIONS = Path("/workspace/work/connected-agent-sessions")


class ConnectedAppAuth(httpx.Auth):
    """Sends each request to a connected app as the person this app serves.

    The session, or an automation's delegation, is resolved when the request
    is sent, not when the client is built, so a client kept across requests
    carries whoever each request serves.
    """

    def __init__(self, app_id: str) -> None:
        if not app_id.strip():
            raise ValueError("connected app ID is required")
        self._app_id = app_id.strip()

    def sync_auth_flow(
        self, request: httpx.Request
    ) -> Generator[httpx.Request, httpx.Response]:
        self._authenticate(request)
        yield request

    async def async_auth_flow(
        self, request: httpx.Request
    ) -> AsyncGenerator[httpx.Request, httpx.Response]:
        self._authenticate(request)
        yield request

    def _authenticate(self, request: httpx.Request) -> None:
        grant = current_automation_grant()
        if grant is not None:
            authorize_automation(grant, "app", self._app_id)
            request.headers[AUTOMATION_GRANT_HEADER] = grant
            return
        request.headers.update(headers_for_app(self._app_id))


def headers_for_app(app_id: str) -> dict[str, str]:
    """Return the headers that call app app_id as the person this request serves.

    app_id is the ID the connected app runs as, not the ID this app's code
    names it by when the two differ. Raises RuntimeError when no person is
    behind the call, ValueError for a phone caller, and NoAccessError when the
    person cannot use the app.
    """
    target = app_id.strip()
    if not target:
        raise ValueError("connected app ID is required")
    if os.environ.get("IS_WORKSPACE") == "true":
        return _staged_headers("app", target)
    return _person_headers("app", target, current_user_session())


def headers_for_agent(user_session: str, agent_id: str) -> dict[str, str]:
    """Return the headers that call agent agent_id as the person user_session names.

    user_session is the session this app accepted for the current request;
    agent_id is the ID the agent runs as. Raises ValueError for a phone caller
    and NoAccessError when the person cannot use the agent.
    """
    target = agent_id.strip()
    if not target:
        raise ValueError("connected agent ID is required")
    session = user_session.strip()
    if not session:
        raise ValueError("atlas user session is required")
    if os.environ.get("IS_WORKSPACE") == "true":
        return _staged_headers("agent", target)
    return _person_headers("agent", target, session)


def _staged_headers(kind: Literal["app", "agent"], target: str) -> dict[str, str]:
    # The target's own calls for the builder need the sessions staged beside
    # its session, which it finds in the bundle sent with the call.
    root, session_file, targets_file = (
        (STAGED_APP_SESSIONS, "runtime-session", "target-sessions")
        if kind == "app"
        else (STAGED_AGENT_SESSIONS, "agent-session", "agent-target-sessions")
    )
    directory = root / target.lower()
    headers = {
        USER_SESSION_HEADER: _staged_file(directory / session_file, kind, target)
    }
    # TEMPORARY: A target still on the organization's key takes its session
    # alone, so Atlas stages no sessions beside it (Falcon's
    # build/organization_key_window.go). Deleted with that file.
    if not (directory / targets_file).exists():
        return headers
    return {
        **headers,
        TARGET_SESSIONS_HEADER: _staged_file(directory / targets_file, kind, target),
    }


def _staged_file(path: Path, kind: str, target: str) -> str:
    if not path.is_file():
        raise RuntimeError(f"no session is staged for connected {kind} {target}")
    token = path.read_text().strip()
    if not token:
        raise RuntimeError(f"the session staged for connected {kind} {target} is empty")
    return token


def _person_headers(
    kind: Literal["app", "agent"], target: str, session: str
) -> dict[str, str]:
    # This app's runtime verified the session before the request reached this
    # code. A phone caller's request carries no sessions for other targets;
    # reading its subject here only names that refusal before the call.
    try:
        # nosemgrep: python.jwt.security.unverified-jwt-decode.unverified-jwt-decode -- this app's runtime verified the session; only its subject is read here
        subject = jwt.decode(session, options={"verify_signature": False}).get("sub")
    except jwt.InvalidTokenError as exc:
        raise ValueError("atlas user session is invalid") from exc
    if not isinstance(subject, str) or not subject.strip():
        raise ValueError("atlas user session has no person")
    if subject.startswith(CALLER_SUBJECT_PREFIX):
        raise ValueError("a phone caller cannot call connected apps or agents")
    return target_session_headers(kind, target)
