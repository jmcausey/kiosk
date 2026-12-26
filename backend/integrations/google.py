"""Read-only Google Calendar and Gmail integrations.

OAuth credentials are encrypted at rest. Each service is authorized separately.
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from email.utils import parseaddr
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

router = APIRouter(prefix="/api/v1/integrations/google", tags=["Google"])
ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("KIOSK_DATA_DIR", str(ROOT / "data")))
if not DATA_DIR.is_absolute():
    DATA_DIR = ROOT / DATA_DIR
DB_PATH = DATA_DIR / "integrations.sqlite3"
CLIENT_FILE = os.getenv("GOOGLE_CLIENT_SECRETS_FILE", str(ROOT / "config" / "google-oauth-client.json"))
REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://127.0.0.1:8000/api/v1/integrations/google/callback")
SCOPES = {
    "calendar": ["https://www.googleapis.com/auth/calendar.events.readonly"],
    # Needed for sender, subject, and Gmail-generated message snippets.
    "gmail": ["https://www.googleapis.com/auth/gmail.readonly"],
}
# Older Kiosk builds requested this narrower scope. Google may include it in
# the response when the user has already granted it to this OAuth client.
LEGACY_SCOPES = ["https://www.googleapis.com/auth/gmail.metadata"]


def _fernet() -> Fernet:
    key = os.getenv("KIOSK_TOKEN_ENCRYPTION_KEY")
    if not key:
        raise HTTPException(503, "Google integration is not configured: set KIOSK_TOKEN_ENCRYPTION_KEY.")
    try:
        return Fernet(key.encode())
    except (ValueError, TypeError) as exc:
        raise HTTPException(500, "KIOSK_TOKEN_ENCRYPTION_KEY must be a valid Fernet key.") from exc


def _db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        DB_PATH.parent.chmod(0o700)
    except OSError:
        pass
    connection = sqlite3.connect(DB_PATH)
    connection.execute("""CREATE TABLE IF NOT EXISTS google_credentials (
        service TEXT PRIMARY KEY,
        encrypted_credentials BLOB NOT NULL,
        updated_at TEXT NOT NULL
    )""")
    try:
        DB_PATH.chmod(0o600)
    except OSError:
        pass
    return connection


def _save_credentials(service: str, credentials: Credentials) -> None:
    encrypted = _fernet().encrypt(credentials.to_json().encode())
    with _db() as connection:
        connection.execute(
            "INSERT INTO google_credentials(service, encrypted_credentials, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(service) DO UPDATE SET encrypted_credentials=excluded.encrypted_credentials, updated_at=excluded.updated_at",
            (service, encrypted, datetime.now(timezone.utc).isoformat()),
        )


def _load_credentials(service: str) -> Credentials | None:
    with _db() as connection:
        row = connection.execute(
            "SELECT encrypted_credentials FROM google_credentials WHERE service = ?", (service,)
        ).fetchone()
    if not row:
        return None
    try:
        payload = _fernet().decrypt(row[0]).decode()
    except InvalidToken as exc:
        raise HTTPException(500, "Stored Google credentials could not be decrypted. Check the encryption key.") from exc
    return Credentials.from_authorized_user_info(json.loads(payload), SCOPES[service])


def _flow(
    service: str,
    state: str | None = None,
    code_verifier: str | None = None,
) -> Flow:
    client_file = Path(CLIENT_FILE)
    if not client_file.is_absolute():
        client_file = ROOT / client_file
    if not client_file.is_file():
        raise HTTPException(
            503,
            "Google OAuth client file is missing. See config/google-oauth-client.example.json.",
        )

    flow = Flow.from_client_secrets_file(
        str(client_file),
        scopes=SCOPES[service],
        state=state,
        code_verifier=code_verifier,
    )
    flow.redirect_uri = REDIRECT_URI
    return flow


def _authorized_credentials(service: str) -> Credentials:
    credentials = _load_credentials(service)
    if not credentials:
        raise HTTPException(404, f"Google {service} is not connected.")
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(GoogleRequest())
        _save_credentials(service, credentials)
    if not credentials.valid:
        raise HTTPException(401, f"Google {service} authorization expired. Reconnect the service.")
    return credentials


@router.get("/status")
def google_status() -> dict[str, Any]:
    with _db() as connection:
        rows = connection.execute("SELECT service, updated_at FROM google_credentials").fetchall()
    connected = {service: {"connected": True, "updated_at": updated} for service, updated in rows}
    return {service: connected.get(service, {"connected": False}) for service in SCOPES}


@router.get("/connect/{service}")
def connect_google(service: str, request: Request):
    if service not in SCOPES:
        raise HTTPException(404, "Supported services are calendar and gmail.")

    if not os.getenv("KIOSK_SESSION_SECRET"):
        raise HTTPException(503, "Set a unique KIOSK_SESSION_SECRET before connecting Google.")

    _fernet()
    flow = _flow(service)
    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )

    request.session["google_oauth_state"] = state
    request.session["google_oauth_service"] = service
    request.session[f"google_oauth_code_verifier_{service}"] = flow.code_verifier
    return RedirectResponse(authorization_url)


@router.get("/callback")
def google_callback(request: Request):
    service = request.session.pop("google_oauth_service", None)
    expected_state = request.session.pop("google_oauth_state", None)
    returned_state = request.query_params.get("state")

    if service not in SCOPES or not expected_state or returned_state != expected_state:
        raise HTTPException(400, "Google OAuth state validation failed. Start the connection again.")

    code_verifier = request.session.pop(f"google_oauth_code_verifier_{service}", None)
    if not code_verifier:
        raise HTTPException(400, "Google OAuth PKCE verifier is missing. Start the connection again.")
    if request.query_params.get("error"):
        raise HTTPException(400, "Google authorization was not completed.")

    # Google returns the scopes actually granted for this authorization.
    # With incremental authorization this can be just the requested service's
    # scope, or it can include scopes granted in an earlier consent. Match
    # OAuthlib's expected scope to Google's response while ensuring that the
    # requested permission was actually granted.
    returned_scopes = request.query_params.get("scope", "").split()
    if not set(SCOPES[service]).issubset(returned_scopes):
        raise HTTPException(
            400,
            "Google did not grant the permission Kiosk requested. Start the connection again.",
        )

    flow = _flow(service, state=expected_state, code_verifier=code_verifier)
    flow.oauth2session.scope = returned_scopes
    flow.fetch_token(authorization_response=str(request.url))
    _save_credentials(service, flow.credentials)
    return RedirectResponse("/setup?connected=" + service, status_code=303)


@router.delete("/disconnect/{service}")
def disconnect_google(service: str) -> dict[str, str]:
    if service not in SCOPES:
        raise HTTPException(404, "Supported services are calendar and gmail.")
    with _db() as connection:
        connection.execute("DELETE FROM google_credentials WHERE service = ?", (service,))
    return {"status": "disconnected", "service": service}


@router.get("/calendar/next")
def next_calendar_events() -> dict[str, Any]:
    credentials = _authorized_credentials("calendar")
    service = build("calendar", "v3", credentials=credentials, cache_discovery=False)
    now = datetime.now(timezone.utc)
    result = service.events().list(
        calendarId="primary",
        timeMin=now.isoformat(),
        timeMax=(now + timedelta(days=1)).isoformat(),
        maxResults=5,
        singleEvents=True,
        orderBy="startTime",
    ).execute()
    show_details = os.getenv("KIOSK_SHOW_EVENT_DETAILS", "false").lower() == "true"
    events = []
    for item in result.get("items", []):
        start = item.get("start", {}).get("dateTime", item.get("start", {}).get("date"))
        events.append({
            "id": item.get("id"),
            "start": start,
            "all_day": "date" in item.get("start", {}),
            "title": item.get("summary", "Scheduled event") if show_details else "Scheduled event",
            "summary": item.get("description", "") if show_details else "",
            "location": item.get("location") if show_details else None,
        })
    return {"events": events, "details_visible": show_details}


@router.get("/gmail/unread")
def gmail_unread() -> dict[str, int]:
    credentials = _authorized_credentials("gmail")
    service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
    result = service.users().messages().list(
        userId="me", labelIds=["INBOX", "UNREAD"], maxResults=1
    ).execute()
    return {"unread": int(result.get("resultSizeEstimate", 0))}


@router.get("/gmail/messages")
def gmail_messages(limit: int = 8) -> dict[str, Any]:
    """Return a small set of unread inbox message headers and Gmail snippets.

    Message bodies and attachments are never fetched or persisted.
    """
    if not 1 <= limit <= 12:
        raise HTTPException(400, "limit must be between 1 and 12.")

    credentials = _authorized_credentials("gmail")
    service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
    listing = service.users().messages().list(
        userId="me",
        labelIds=["INBOX", "UNREAD"],
        maxResults=limit,
    ).execute()

    messages = []
    for item in listing.get("messages", []):
        try:
            message = service.users().messages().get(
                userId="me",
                id=item["id"],
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            ).execute()
        except Exception:
            # One malformed or unavailable message should not hide the others.
            continue

        headers = {
            header.get("name", "").lower(): header.get("value", "")
            for header in message.get("payload", {}).get("headers", [])
        }
        sender_name, sender_address = parseaddr(headers.get("from", ""))
        sender = sender_name or sender_address or headers.get("from", "Unknown sender")
        internal_date = message.get("internalDate")
        received_at = None
        if internal_date:
            try:
                received_at = datetime.fromtimestamp(
                    int(internal_date) / 1000, tz=timezone.utc
                ).isoformat()
            except (TypeError, ValueError, OSError):
                received_at = None

        messages.append({
            "id": message.get("id", item["id"]),
            "sender": sender,
            "subject": headers.get("subject", "(No subject)"),
            "snippet": message.get("snippet", ""),
            "received_at": received_at,
        })

    return {
        "unread": int(listing.get("resultSizeEstimate", 0)),
        "messages": messages,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
