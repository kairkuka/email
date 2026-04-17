"""
Shared types for mail providers.

New providers (Gmail, SMTP, …) implement the MailProvider Protocol
and return SendResult.  Nothing in the route layer imports a
provider directly — all traffic goes through MailService or
ReplySyncService.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable


class ProviderError(Exception):
    """Raised when a mail provider call fails in a recoverable way."""


@dataclass
class SendResult:
    provider: str
    provider_message_id: str | None
    provider_thread_id: str | None
    sent_at: datetime


@dataclass
class InboundMessage:
    """Normalized inbound message returned by provider inbox fetch."""

    provider_message_id: str
    provider_thread_id: str | None
    subject: str | None
    body_preview: str | None
    from_email: str
    from_name: str | None
    received_at: datetime
    internet_message_id: str | None = None


@runtime_checkable
class MailProvider(Protocol):
    def send_email(self, to_email: str, subject: str, body: str) -> SendResult: ...

    def fetch_inbox_messages(self, max_results: int = 50) -> list[InboundMessage]: ...
