# Import all models here so that:
# 1. Alembic autogenerate sees every table when it imports this module.
# 2. Callers can do `from app.models import Campaign` without deep paths.
from app.models.campaign import Campaign
from app.models.discovery_result import DiscoveryResult
from app.models.discovery_search import DiscoverySearch
from app.models.draft import Draft
from app.models.event_log import EventLog
from app.models.investor import Investor
from app.models.lead import Lead
from app.models.lead_sequence_state import LeadSequenceState
from app.models.message import Message
from app.models.region_playbook import RegionPlaybook
from app.models.sequence_step import SequenceStep
from app.models.sequence_template import SequenceTemplate

__all__ = [
    "Campaign",
    "DiscoveryResult",
    "DiscoverySearch",
    "Draft",
    "EventLog",
    "Investor",
    "Lead",
    "LeadSequenceState",
    "Message",
    "RegionPlaybook",
    "SequenceStep",
    "SequenceTemplate",
]
