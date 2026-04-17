"""
Shared types for mail providers.

New providers (Gmail, SMTP, …) implement the MailProvider Protocol
and return SendResult.  Nothing in the route layer imports a
provider directly — all traffic goes through MailService.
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


@runtime_checkable
class MailProvider(Protocol):
    def send_email(self, to_email: str, subject: str, body: str) -> SendResult: ...
