"""Price parsing, condition detection, landed cost, and unit price helpers."""

from __future__ import annotations

import re
from typing import Any, Optional

_AUD_RE = re.compile(r"\bA\$\s*\d+(?:,\d{3})*(?:\.\d{1,2})?", re.IGNORECASE)
_NZD_APPROX_RE = re.compile(r"~?\s*NZ\$\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)", re.IGNORECASE)
_WAS_RE = re.compile(
    r"(?:was|rrp|reg(?:ular)?|orig(?:inal)?)\s*[:\-]?\s*(?:NZ)?\$\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)",
    re.IGNORECASE,
)
_DISCOUNT_RANGE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*[-–~to]+\s*(\d+(?:\.\d+)?)\s*%\s*off", re.IGNORECASE)
_DISCOUNT_SINGLE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%\s*off", re.IGNORECASE)
_SHIPPING_FREE_RE = re.compile(
    r"(?:\$0\s*C&C|free\s+(?:shipping|delivery|postage|c&c|click\s*&\s*collect)|\bdelivered\b)",
    re.IGNORECASE,
)
_SHIPPING_COST_RE = re.compile(
    r"\+\s*\$\s*(\d+(?:\.\d{1,2})?)\s*(?:ship(?:ping)?|deliv(?:ery)?|post(?:age)?)",
    re.IGNORECASE,
)
_FREE_PREFIX_RE = re.compile(r"^\s*free\s*[:\-]", re.IGNORECASE)
_BOGO_RE = re.compile(r"\b(?:buy\s+\d+\s+)?get\s+(?:one|\d+)\s+free\b", re.IGNORECASE)

# Threshold / shipping-condition patterns that should NOT be treated as item price
_THRESHOLD_RE = re.compile(
    r"(?:\$\s*\d+(?:,\d{3})*(?:\.\d{1,2})?\s*(?:C&C|order|orders|spend|min(?:imum)?\s*spend|\+\s*order))"
    r"|(?:(?:min(?:imum)?\s*spend|spend|orders?\s*(?:over|above)|over)\s*(?:NZ)?\$\s*\d+(?:,\d{3})*(?:\.\d{1,2})?)",
    re.IGNORECASE,
)
_DISCOUNT_AMOUNT_RE = re.compile(
    r"(?:(?:save|get|up\s+to)\s+(?:NZ)?\$\s*\d+(?:,\d{3})*(?:\.\d{1,2})?(?:\s*(?:off|cashback|back|discount|voucher|credit|bonus))?)"
    r"|(?:(?:NZ)?\$\s*\d+(?:,\d{3})*(?:\.\d{1,2})?\s*(?:off|cashback|back|discount|voucher|credit|bonus))",
    re.IGNORECASE,
)
_GENERIC_PRICE_RE = re.compile(r"(?:NZ)?\$\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)", re.IGNORECASE)


def parse_prices(title: str) -> dict[str, Optional[float]]:
    """Extract price_nzd, was_price_nzd, discount_pct, and shipping_nzd from a deal title."""
    price_nzd: Optional[float] = None
    was_price_nzd: Optional[float] = None
    discount_pct: Optional[float] = None
    shipping_nzd: Optional[float] = None

    if not title:
        return {
            "price_nzd": None,
            "was_price_nzd": None,
            "discount_pct": None,
            "shipping_nzd": None,
        }

    # Shipping detection
    if _SHIPPING_FREE_RE.search(title):
        shipping_nzd = 0.0
    else:
        ship_m = _SHIPPING_COST_RE.search(title)
        if ship_m:
            shipping_nzd = float(ship_m.group(1))

    # Discount percentage detection (range takes lower bound)
    range_m = _DISCOUNT_RANGE_RE.search(title)
    if range_m:
        discount_pct = float(range_m.group(1))
    else:
        single_m = _DISCOUNT_SINGLE_RE.search(title)
        if single_m:
            discount_pct = float(single_m.group(1))

    # Was / RRP price
    was_m = _WAS_RE.search(title)
    if was_m:
        was_price_nzd = float(was_m.group(1).replace(",", ""))

    # Free prefix (e.g. "Free: ..." or "Free - ..."), excluding "Get One Free"
    if _FREE_PREFIX_RE.search(title) and not _BOGO_RE.search(title):
        price_nzd = 0.0
    else:
        # Remove AUD amounts, was/RRP, shipping costs, and spend thresholds before scanning item price
        cleaned = _AUD_RE.sub(" ", title)
        cleaned = _WAS_RE.sub(" ", cleaned)
        cleaned = _SHIPPING_COST_RE.sub(" ", cleaned)
        cleaned = _THRESHOLD_RE.sub(" ", cleaned)
        cleaned = _DISCOUNT_AMOUNT_RE.sub(" ", cleaned)

        nz_m = _NZD_APPROX_RE.search(cleaned)
        if nz_m:
            price_nzd = float(nz_m.group(1).replace(",", ""))
        else:
            gen_m = _GENERIC_PRICE_RE.search(cleaned)
            if gen_m:
                price_nzd = float(gen_m.group(1).replace(",", ""))

    if discount_pct is None and price_nzd is not None and was_price_nzd is not None and was_price_nzd > 0:
        if price_nzd <= was_price_nzd:
            discount_pct = round((1.0 - price_nzd / was_price_nzd) * 100.0, 1)

    return {
        "price_nzd": price_nzd,
        "was_price_nzd": was_price_nzd,
        "discount_pct": discount_pct,
        "shipping_nzd": shipping_nzd,
    }


_CONDITION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "member_only",
        re.compile(
            r"(?:\bmembers?\s*only\b|\[[^\]]*members?[^\]]*\]|\bclub\s*price\b|\bvip\b|\bmembership\s+required\b|会员专享|仅限会员|会员价)",
            re.IGNORECASE,
        ),
    ),
    (
        "min_spend",
        re.compile(
            r"(?:\bmin(?:imum)?\s*spend\b|\bspend\s+\$\d+|\bon\s+\$\d+\+?\s*orders?\b|\borders?\s+over\s+\$\d+|满\s*\d+|满减)",
            re.IGNORECASE,
        ),
    ),
    (
        "in_store_only",
        re.compile(
            r"(?:\bin[\s\-]?store\s*only\b|\binstore\s*only\b|仅限门店|门店自提|店内购买)",
            re.IGNORECASE,
        ),
    ),
    (
        "limited_stock",
        re.compile(
            r"(?:\blimited\s*stock\b|\bwhile\s*stocks?\s*last\b|\blimited\s*quantity\b|数量有限|限量|售完即止)",
            re.IGNORECASE,
        ),
    ),
    (
        "targeted",
        re.compile(
            r"(?:\btargeted\b|\[[^\]]*targeted[^\]]*\]|\bselected\s*accounts?\b|\byMMV\b|定向|部分用户)",
            re.IGNORECASE,
        ),
    ),
    (
        "code_required",
        re.compile(
            r"(?:\bcode\s*[:\-]|\buse\s*code\b|\bpromo\s*code\b|\bcoupon\s*code\b|\bvoucher\s*code\b|优惠码|折扣码)",
            re.IGNORECASE,
        ),
    ),
    (
        "signup_required",
        re.compile(
            r"(?:\bsign[\s\-]?up\s*required\b|\bnew\s*(?:customers?|members?|users?)\s*only\b|\bregister\s*to\b|需注册|新用户专享)",
            re.IGNORECASE,
        ),
    ),
]


def detect_conditions(text: str) -> list[str]:
    """Detect deal conditions from title/description using EN/ZH keywords."""
    if not text:
        return []
    found: list[str] = []
    for name, pattern in _CONDITION_PATTERNS:
        if pattern.search(text):
            found.append(name)
    return found


def landed_price(
    item: float,
    shipping: Optional[float] = None,
    tax: Optional[float] = None,
    promo: float = 0.0,
    cashback_pct: Optional[float] = None,
    cashback_cap: Optional[float] = None,
) -> dict[str, Any]:
    """Compute landed total = item + shipping + tax - promo.

    If shipping or tax is None, total is None with an explanatory note.
    Cashback is always reported separately and never subtracted from total.
    """
    missing: list[str] = []
    if shipping is None:
        missing.append("shipping")
    if tax is None:
        missing.append("tax")

    total: Optional[float]
    note: Optional[str] = None
    if missing:
        total = None
        note = f"Total unknown: missing {', '.join(missing)}"
    else:
        assert shipping is not None and tax is not None
        total = round(max(0.0, item + shipping + tax - promo), 2)

    cashback_nzd: Optional[float] = None
    if cashback_pct is not None and cashback_pct > 0:
        cb = item * (cashback_pct / 100.0)
        if cashback_cap is not None:
            cb = min(cb, cashback_cap)
        cashback_nzd = round(cb, 2)

    return {
        "item_nzd": round(item, 2),
        "shipping_nzd": round(shipping, 2) if shipping is not None else None,
        "tax_nzd": round(tax, 2) if tax is not None else None,
        "promo_nzd": round(promo, 2),
        "total_nzd": total,
        "cashback_nzd": cashback_nzd,
        "note": note,
    }


_UNIT_RE = re.compile(
    r"^\s*(\d+(?:\.\d+)?)\s*(kg|g|l|ml|pack|pk|each|ea|pcs|ct)\s*$",
    re.IGNORECASE,
)


def unit_price(price: float, quantity_str: str) -> dict[str, Any]:
    """Normalize price for quantities like 500g, 1kg, 750ml, 2L, 6 pack into $/100g, $/100ml, or $/each."""
    cleaned = re.sub(r"[\-\s]+", "", quantity_str.strip().lower())
    # Handle "6pack" -> "6 pack"
    m = _UNIT_RE.match(quantity_str.strip())
    if not m:
        m = _UNIT_RE.match(cleaned)
    if not m:
        raise ValueError(f"Unsupported quantity format: {quantity_str!r}")

    qty = float(m.group(1))
    unit = m.group(2).lower()
    if qty <= 0:
        raise ValueError("Quantity must be positive")

    if unit == "g":
        per_unit = price / (qty / 100.0)
        norm_unit = "$/100g"
    elif unit == "kg":
        per_unit = price / (qty * 10.0)
        norm_unit = "$/100g"
    elif unit == "ml":
        per_unit = price / (qty / 100.0)
        norm_unit = "$/100ml"
    elif unit == "l":
        per_unit = price / (qty * 10.0)
        norm_unit = "$/100ml"
    else:
        per_unit = price / qty
        norm_unit = "$/each"

    return {
        "price_nzd": round(price, 2),
        "quantity": quantity_str.strip(),
        "unit_price_nzd": round(per_unit, 2),
        "unit": norm_unit,
    }
