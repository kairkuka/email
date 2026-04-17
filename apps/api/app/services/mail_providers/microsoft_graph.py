"""
Microsoft Graph mail provider.

Uses the OAuth2 client-credentials flow to obtain a token, then creates a
message draft in the sender mailbox and immediately sends it via Graph API.
The two-step create-then-send approach is used so we can capture the
provider_message_id and provider_thread_id from the draft response.

Inbox fetch uses the mailFolders/inbox/messages endpoint, ordered by
receivedDateTime descending.

All HTTP calls are synchronous (httpx).  This keeps the provider simple and
consistent with the rest of the sync FastAPI codebase.
"""
import logging
from datetime import datetime, timezone

import httpx

from app.core.config import Settings
from app.services.mail_providers.base import InboundMessage, ProviderError, SendResult

logger = logging.getLogger(__name__)

_GRAPH_SCOPE = "https://graph.microsoft.com/.default"
_INBOX_SELECT = (
    "id,internetMessageId,conversationId,subject,bodyPreview,from,receivedDateTime"
)


class GraphMailProvider:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def send_email(self, to_email: str, subject: str, body: str) -> SendResult:
        token = self._get_token()
        message_id, conversation_id = self._create_and_send(token, to_email, subject, body)
        return SendResult(
            provider="outlook",
            provider_message_id=message_id,
            provider_thread_id=conversation_id,
            sent_at=datetime.now(timezone.utc),
        )

    def fetch_inbox_messages(self, max_results: int = 50) -> list[InboundMessage]:
        token = self._get_token()
        return self._list_inbox(token, max_results)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _get_token(self) -> str:
        s = self._settings
        if not all([s.microsoft_tenant_id, s.microsoft_client_id, s.microsoft_client_secret]):
            raise ProviderError(
                "Microsoft Graph is not configured. "
                "Set MICROSOFT_TENANT_ID, MICROSOFT_CLIENT_ID, MICROSOFT_CLIENT_SECRET."
            )

        url = f"{s.microsoft_authority_url}/{s.microsoft_tenant_id}/oauth2/v2.0/token"
        try:
            resp = httpx.post(
                url,
                data={
                    "grant_type": "client_credentials",
                    "client_id": s.microsoft_client_id,
                    "client_secret": s.microsoft_client_secret,
                    "scope": _GRAPH_SCOPE,
                },
                timeout=15,
            )
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error("Graph token fetch failed: %s", exc)
            raise ProviderError(f"Failed to obtain access token: {exc}") from exc

        return resp.json()["access_token"]

    def _create_and_send(
        self, token: str, to_email: str, subject: str, body: str
    ) -> tuple[str | None, str | None]:
        """
        Step 1: create a draft message → get message id + conversationId.
        Step 2: send the draft.
        Returns (provider_message_id, provider_thread_id).
        """
        s = self._settings
        if not s.microsoft_sender_email:
            raise ProviderError("MICROSOFT_SENDER_EMAIL is not configured.")

        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        base = s.microsoft_graph_base_url
        sender = s.microsoft_sender_email

        # -- Step 1: create draft in mailbox ----------------------------------
        payload = {
            "subject": subject,
            "body": {"contentType": "Text", "content": body},
            "toRecipients": [{"emailAddress": {"address": to_email}}],
        }
        try:
            create_resp = httpx.post(
                f"{base}/users/{sender}/messages",
                json=payload,
                headers=headers,
                timeout=20,
            )
            create_resp.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error("Graph create message failed: %s", exc)
            raise ProviderError(f"Failed to create message draft: {exc}") from exc

        msg_data = create_resp.json()
        msg_id: str | None = msg_data.get("id")
        conv_id: str | None = msg_data.get("conversationId")

        if not msg_id:
            raise ProviderError("Graph did not return a message id after create.")

        # -- Step 2: send the draft -------------------------------------------
        try:
            send_resp = httpx.post(
                f"{base}/users/{sender}/messages/{msg_id}/send",
                headers=headers,
                timeout=20,
            )
            send_resp.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error("Graph send message failed: %s", exc)
            raise ProviderError(f"Failed to send message: {exc}") from exc

        return msg_id, conv_id

    def _list_inbox(self, token: str, max_results: int) -> list[InboundMessage]:
        s = self._settings
        if not s.microsoft_sender_email:
            raise ProviderError("MICROSOFT_SENDER_EMAIL is not configured.")

        headers = {"Authorization": f"Bearer {token}"}
        base = s.microsoft_graph_base_url
        sender = s.microsoft_sender_email
        url = f"{base}/users/{sender}/mailFolders/inbox/messages"

        try:
            resp = httpx.get(
                url,
                headers=headers,
                params={
                    "$top": max_results,
                    "$select": _INBOX_SELECT,
                    "$orderby": "receivedDateTime desc",
                },
                timeout=30,
            )
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error("Graph inbox fetch failed: %s", exc)
            raise ProviderError(f"Failed to fetch inbox: {exc}") from exc

        messages: list[InboundMessage] = []
        for item in resp.json().get("value", []):
            from_addr = item.get("from", {}).get("emailAddress", {})
            received_raw: str = item.get("receivedDateTime", "")
            try:
                received_at = datetime.fromisoformat(received_raw.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                received_at = datetime.now(timezone.utc)

            messages.append(
                InboundMessage(
                    provider_message_id=item["id"],
                    provider_thread_id=item.get("conversationId"),
                    subject=item.get("subject"),
                    body_preview=item.get("bodyPreview"),
                    from_email=from_addr.get("address", ""),
                    from_name=from_addr.get("name"),
                    received_at=received_at,
                    internet_message_id=item.get("internetMessageId"),
                )
            )
        return messages
