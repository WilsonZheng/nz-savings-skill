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
    # Expiry provenance (rule 1): expires_at may only come from the feed
    # expiry attribute, the original post text, or a merchant page that
    # states a deadline. Never inferred from publish date or promo cycles.
    expires_source: Optional[str] = None  # "feed" | "post" | "merchant" | None
    expiry_kind: Optional[str] = None  # "order" | "booking" | "use" | None
    # Verification level (rule 3), shown in digest; does not affect score.
    verification_level: str = "feed_only"
    verification_date: Optional[str] = None
    # Condition details (rule 4); None = unknown, never guessed.
    promo_code: Optional[str] = None
    participating_locations: Optional[str] = None
    benefit_validity: Optional[str] = None
    per_customer_limit: Optional[str] = None
    # Rule 2: original post marked expired but merchant page still lists it.
    merchant_still_listed: Optional[bool] = None
    # Rule 7: stock item rechecked against the original post and still live.
    reverified_live: bool = False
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

    @property
    def expiry_label(self) -> str:
        """Deadline label with provenance; unknown stays unknown (rule 1)."""
        if not self.expires_at or not self.expires_source:
            return "截止日未知 (deadline unknown)"
        kind = {"order": "下单截止", "booking": "预约截止", "use": "完成/使用截止"}.get(
            self.expiry_kind or "", "截止"
        )
        return f"{kind} {self.expires_at[:10]} (来源: {self.expires_source})"

    @property
    def verification_label(self) -> str:
        """Human-readable verification level (rule 3)."""
        labels = {
            "merchant_checked": "商家页已核对",
            "feed_only": "仅原帖核对，商家页未核对/无法访问",
            "code_unverified": "优惠码/结账价未验证",
            "partial_platform": "部分平台已核对",
        }
        label = labels.get(self.verification_level, self.verification_level)
        if self.verification_level == "merchant_checked" and self.verification_date:
            label += f" ({self.verification_date})"
        return label

    def to_dict(self) -> dict[str, Any]:
        """Convert to a JSON-serializable dict including is_expired."""
        data = asdict(self)
        data["is_expired"] = self.is_expired
        data["expiry_label"] = self.expiry_label
        data["verification_label"] = self.verification_label
        return data
