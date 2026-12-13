"""Data models for NZ Savings Skill."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    """Parse an ISO-8601 or RFC-2822-like datetime string into UTC datetime."""
    if not value:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


@dataclass
class Deal:
    """Represents a single deal observation. Unknown fields remain None."""

    title: str
    source: str
    deal_url: Optional[str] = None
    merchant_url: Optional[str] = None
    merchant: Optional[str] = None
    category: Optional[str] = None
    price_nzd: Optional[float] = None
    was_price_nzd: Optional[float] = None
    discount_pct: Optional[float] = None
    shipping_nzd: Optional[float] = None
    currency: Optional[str] = None
    votes_pos: Optional[int] = None
    votes_neg: Optional[int] = None
    published_at: Optional[str] = None
    expires_at: Optional[str] = None
    expired: Optional[bool] = None
    conditions: list[str] = field(default_factory=list)
    checked_at: Optional[str] = None
    confidence: Optional[str] = None
    score: Optional[float] = None
    score_reasons: list[str] = field(default_factory=list)

    @property
    def is_expired(self) -> bool:
        """Return True if explicitly marked expired or expires_at is in the past."""
        if self.expired is True:
            return True
        exp_dt = _parse_iso_datetime(self.expires_at)
        if exp_dt is not None:
            return exp_dt <= datetime.now(timezone.utc)
        return False

    def to_dict(self) -> dict[str, Any]:
        """Convert to a JSON-serializable dict including is_expired."""
        data = asdict(self)
        data["is_expired"] = self.is_expired
        return data
