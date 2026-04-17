"""add_region_playbooks_table

Revision ID: 53345071cf9c
Revises: 4c836846f387
Create Date: 2026-04-17 17:32:19.572782

"""
import uuid
from datetime import datetime, timezone
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '53345071cf9c'
down_revision: Union[str, Sequence[str], None] = '4c836846f387'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_NOW = datetime.now(timezone.utc)

_SEED_PLAYBOOKS = [
    {
        "region_key": "MENA",
        "display_name": "MENA",
        "tone": "formal and relationship-focused",
        "opening_style": (
            "Begin with a reference to shared regional interest or institutional recognition"
        ),
        "proof_points": ["institutional partnerships", "regional traction", "government alignment"],
        "cta_style": "Request an introductory call or virtual meeting at your convenience",
        "objection_notes": (
            "Investors may prioritize trust signals and long-term relationships over short-term metrics"
        ),
        "scoring_notes": (
            "Weight institutional trust, regional relevance, and relationship signals more heavily"
        ),
    },
    {
        "region_key": "Southeast Asia",
        "display_name": "Southeast Asia",
        "tone": "direct and pragmatic",
        "opening_style": "Lead with tangible traction metrics and market opportunity size",
        "proof_points": ["revenue growth", "user expansion", "Southeast Asia market fit"],
        "cta_style": "Propose a focused 20-minute call to walk through key metrics",
        "objection_notes": (
            "Investors often focus on practical traction and regional expansion potential"
        ),
        "scoring_notes": "Weight traction data, Southeast Asia expansion relevance, and scalability",
    },
    {
        "region_key": "Central Asia",
        "display_name": "Central Asia",
        "tone": "respectful and locally grounded",
        "opening_style": "Acknowledge regional context and proximity to key markets",
        "proof_points": ["local market understanding", "regional partnerships", "cross-border potential"],
        "cta_style": "Invite a conversation about regional market dynamics and your positioning",
        "objection_notes": (
            "Investors may focus on regional market understanding and cross-border opportunities"
        ),
        "scoring_notes": "Weight regional knowledge, local partnerships, and market proximity",
    },
    {
        "region_key": "Europe",
        "display_name": "Europe",
        "tone": "professional and compliance-aware",
        "opening_style": "Lead with product clarity, enterprise readiness, and regulatory awareness",
        "proof_points": ["GDPR compliance", "enterprise customers", "revenue clarity"],
        "cta_style": "Request a structured 30-minute product and commercial overview",
        "objection_notes": (
            "Investors typically focus on compliance posture, unit economics, and enterprise readiness"
        ),
        "scoring_notes": (
            "Weight regulatory compliance, enterprise readiness, and clear unit economics"
        ),
    },
    {
        "region_key": "US",
        "display_name": "US",
        "tone": "confident and growth-focused",
        "opening_style": "Lead with market size, differentiation, and velocity signals",
        "proof_points": ["MoM growth", "market differentiation", "competitive moat"],
        "cta_style": "Propose a direct 15-minute intro call this week",
        "objection_notes": (
            "Investors prioritize market size, competitive differentiation, and execution speed"
        ),
        "scoring_notes": "Weight market size, differentiation clarity, and growth velocity",
    },
]


def upgrade() -> None:
    """Upgrade schema."""
    region_playbooks = op.create_table(
        'region_playbooks',
        sa.Column('region_key', sa.String(), nullable=False),
        sa.Column('display_name', sa.String(), nullable=False),
        sa.Column('tone', sa.String(), nullable=True),
        sa.Column('opening_style', sa.Text(), nullable=True),
        sa.Column('proof_points', sa.JSON(), nullable=True),
        sa.Column('cta_style', sa.Text(), nullable=True),
        sa.Column('objection_notes', sa.Text(), nullable=True),
        sa.Column('scoring_notes', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('region_playbooks', schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f('ix_region_playbooks_region_key'), ['region_key'], unique=False
        )

    # Seed default playbooks — one per supported region
    op.bulk_insert(
        region_playbooks,
        [
            {
                "id": str(uuid.uuid4()),
                "is_active": True,
                "created_at": _NOW,
                "updated_at": _NOW,
                **seed,
            }
            for seed in _SEED_PLAYBOOKS
        ],
    )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('region_playbooks', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_region_playbooks_region_key'))
    op.drop_table('region_playbooks')
