# Import all models here so that:
# 1. Alembic autogenerate sees every table when it imports this module.
# 2. Callers can do `from app.models import Campaign` without deep paths.
from app.models.campaign import Campaign
from app.models.draft import Draft
from app.models.event_log import EventLog
from app.models.investor import Investor
from app.models.lead import Lead
from app.models.message import Message

__all__ = ["Campaign", "Draft", "EventLog", "Investor", "Lead", "Message"]
