"""
DraftGenerator — builds suggested draft subject/body from a RegionPlaybook.

All generation is deterministic string assembly; no LLM calls.
The caller is responsible for persisting the result as a Draft if desired.
"""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.region_playbook import RegionPlaybook


@dataclass
class GeneratedDraft:
    subject: str
    body: str
    region_key: str | None
    playbook_id: str | None
    playbook_display_name: str | None
    tone: str | None
    opening_style: str | None
    cta_style: str | None


class DraftGenerator:
    def get_playbook_for_region(
        self, db: Session, region_key: str | None
    ) -> RegionPlaybook | None:
        if not region_key:
            return None
        return (
            db.query(RegionPlaybook)
            .filter(
                RegionPlaybook.region_key == region_key,
                RegionPlaybook.is_active.is_(True),
            )
            .first()
        )

    def generate(self, db: Session, lead_id: str) -> GeneratedDraft:
        from app.models.campaign import Campaign
        from app.models.investor import Investor
        from app.models.lead import Lead

        lead = db.get(Lead, lead_id)
        if lead is None:
            raise ValueError(f"Lead {lead_id!r} not found")

        campaign = db.get(Campaign, lead.campaign_id)
        investor = db.get(Investor, lead.investor_id)

        region_key = campaign.region if campaign else None
        playbook = self.get_playbook_for_region(db, region_key)

        return self.generate_from_playbook(
            playbook,
            campaign_name=campaign.name if campaign else "",
            investor_name=investor.investor_name if investor else "",
            person_name=investor.person_name if investor else None,
            region_key=region_key,
        )

    def generate_from_playbook(
        self,
        playbook: RegionPlaybook | None,
        *,
        campaign_name: str = "",
        investor_name: str = "",
        person_name: str | None = None,
        region_key: str | None = None,
    ) -> GeneratedDraft:
        recipient = person_name or investor_name or "there"
        effective_region = region_key or (playbook.region_key if playbook else None)

        subject = self._build_subject(campaign_name)
        body = self._build_body(playbook, campaign_name, recipient)

        return GeneratedDraft(
            subject=subject,
            body=body,
            region_key=effective_region,
            playbook_id=playbook.id if playbook else None,
            playbook_display_name=playbook.display_name if playbook else None,
            tone=playbook.tone if playbook else None,
            opening_style=playbook.opening_style if playbook else None,
            cta_style=playbook.cta_style if playbook else None,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _build_subject(campaign_name: str) -> str:
        base = campaign_name or "Investment Opportunity"
        return f"{base} — Investment Opportunity" if campaign_name else base

    @staticmethod
    def _build_body(
        playbook: RegionPlaybook | None,
        campaign_name: str,
        recipient_name: str,
    ) -> str:
        company = campaign_name or "our company"

        if playbook is None:
            return (
                f"Hi {recipient_name},\n\n"
                f"I wanted to reach out about an investment opportunity in {company}.\n\n"
                "We have strong traction and are looking for the right partners to help us grow.\n\n"
                "I'd love to schedule a brief call to share more details.\n\n"
                "Best regards,"
            )

        opening_hint = playbook.opening_style or ""
        opening = (
            f"I'm reaching out about {company}. {opening_hint}".strip()
            if opening_hint
            else f"I'm reaching out about {company}."
        )

        if playbook.proof_points:
            points_str = ", ".join(playbook.proof_points)
            proof = f"Our key strengths include: {points_str}."
        else:
            proof = f"{company} is well-positioned with strong fundamentals."

        cta = playbook.cta_style or "I'd love to schedule a call at your earliest convenience."

        return (
            f"Hi {recipient_name},\n\n"
            f"{opening}\n\n"
            f"{proof}\n\n"
            f"{cta}\n\n"
            "Best regards,"
        )
