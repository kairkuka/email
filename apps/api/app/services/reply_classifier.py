"""
Rule-based reply classifier.

Takes the subject and body preview of an inbound message and returns one of
the defined classification labels.  The interface is generic so a future LLM
implementation can be swapped in behind the same boundary.

Classification labels:
  interested       — positive reply, wants to learn more or meet
  ask_for_deck     — requests pitch deck or materials
  ask_for_data_room — requests financials / data room / DD materials
  maybe_later      — soft pass, asks to re-engage in future
  redirect         — refers to another contact at the firm
  pass             — hard pass, not investing
  bounced          — delivery failure / auto-reply bounce
  unclear          — none of the above matched; needs manual review
"""

from dataclasses import dataclass

# ----- label → (action_type, suggested_lead_status, short_reason) -----------

_NEXT_ACTION_MAP: dict[str, tuple[str, str, str]] = {
    "interested":        ("schedule_meeting",  "replied",  "Investor expressed interest — book a call."),
    "ask_for_deck":      ("send_deck",          "replied",  "Investor requested pitch deck."),
    "ask_for_data_room": ("send_data_room",     "replied",  "Investor requested data room / financials."),
    "maybe_later":       ("set_revisit",        "replied",  "Investor asked to reconnect later."),
    "redirect":          ("update_contact",     "replied",  "Investor referred to another contact."),
    "pass":              ("close_lead",         "rejected", "Investor passed."),
    "bounced":           ("mark_bounced",       "bounced",  "Message bounced — verify contact email."),
    "unclear":           ("review_manually",    "replied",  "Reply needs manual review."),
}

# Ordered list of (label, keyword_list).  First match wins.
_RULES: list[tuple[str, list[str]]] = [
    ("bounced", [
        "delivery failed", "undeliverable", "mailer-daemon", "failed to deliver",
        "delivery status notification", "delivery notification", "permanent failure",
        "address not found", "mailbox does not exist", "user unknown",
    ]),
    ("interested", [
        "interested", "love to", "sounds great", "sounds good", "let's chat",
        "lets chat", "keen to", "tell me more", "would love", "great opportunity",
        "excited about", "compelling", "want to learn more",
    ]),
    ("ask_for_deck", [
        "pitch deck", "send deck", "send over the deck", "your deck", "deck?",
        "share your deck", "send materials", "your materials",
    ]),
    ("ask_for_data_room", [
        "data room", "financials", "due diligence", "dd process",
        "audited", "p&l", "revenue breakdown",
    ]),
    ("redirect", [
        "please contact", "reach out to", "my colleague", "cc:", "forward to",
        "contact our", "better person", "right person",
    ]),
    ("maybe_later", [
        "not right now", "check back", "in a few months", "circle back",
        "revisit later", "busy right now", "right now isn't", "touch base later",
        "ping me in", "follow up in",
    ]),
    ("pass", [
        "not a fit", "not investing", "pass on this", "pass on your",
        "decline", "don't invest", "won't invest", "not the right fit",
        "no thank", "doesn't fit", "outside our", "not our focus",
        "not something we", "won't be moving forward",
    ]),
]


@dataclass
class NextActionSuggestion:
    action_type: str
    suggested_status: str
    reason: str


class ReplyClassifier:
    """Stateless rule-based classifier.  Thread-safe; instantiate once."""

    def classify(self, subject: str | None, body_preview: str | None) -> str:
        """Return a classification label for the given message text."""
        text = " ".join(filter(None, [subject, body_preview])).lower()
        for label, keywords in _RULES:
            if any(kw in text for kw in keywords):
                return label
        return "unclear"

    def next_action(self, classification: str) -> NextActionSuggestion:
        """Return the suggested next action for a classification label."""
        action_type, suggested_status, reason = _NEXT_ACTION_MAP.get(
            classification, _NEXT_ACTION_MAP["unclear"]
        )
        return NextActionSuggestion(
            action_type=action_type,
            suggested_status=suggested_status,
            reason=reason,
        )
