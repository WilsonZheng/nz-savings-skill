"""Offline unit tests for NZ Savings Skill (socket disabled)."""

from __future__ import annotations

import io
import json
import os
import socket
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from nz_savings.cli import build_digest, main
from nz_savings.fetching import FetchError, PoliteFetcher
from nz_savings.history import HistoryStore
from nz_savings.models import Deal
from nz_savings.pricing import (
    detect_conditions,
    detect_expiry_kind,
    extract_condition_details,
    landed_price,
    parse_prices,
    unit_price,
)
from nz_savings.scoring import (
    classify_category,
    filter_history_review,
    rank,
    refresh_board,
    score_deal,
)
from nz_savings.sources import mbie_fuel_status, parse_cheapies_rss, parse_mbie_csv


def _block_socket(*args, **kwargs):
    raise RuntimeError("Network access is disabled in offline unit tests")


class OfflineTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._sock_patch = patch.object(socket, "socket", side_effect=_block_socket)
        self._sock_patch.start()

    def tearDown(self) -> None:
        self._sock_patch.stop()


class TestModels(OfflineTestCase):
    def test_unknown_fields_are_none(self) -> None:
        d = Deal(title="Test", source="cheapies:deals")
        self.assertIsNone(d.price_nzd)
        self.assertIsNone(d.was_price_nzd)
        self.assertIsNone(d.shipping_nzd)
        self.assertIsNone(d.merchant_url)
        self.assertFalse(d.is_expired)

    def test_is_expired_flag_and_timestamp(self) -> None:
        d1 = Deal(title="Old", source="test", expired=True)
        self.assertTrue(d1.is_expired)
        past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        d2 = Deal(title="Past", source="test", expires_at=past)
        self.assertTrue(d2.is_expired)
        future = (datetime.now(timezone.utc) + timedelta(hours=12)).isoformat()
        d3 = Deal(title="Future", source="test", expires_at=future)
        self.assertFalse(d3.is_expired)


class TestPricing(OfflineTestCase):
    def test_aud_skipped_for_nzd(self) -> None:
        res = parse_prices("Sony Headphones A$199 (~NZ$219.50) + $0 C&C")
        self.assertEqual(res["price_nzd"], 219.50)
        self.assertEqual(res["shipping_nzd"], 0.0)

    def test_thresholds_not_treated_as_price(self) -> None:
        res = parse_prices("20-50% off Jackets on $99 order Delivered")
        self.assertIsNone(res["price_nzd"])
        self.assertEqual(res["discount_pct"], 20.0)
        self.assertEqual(res["shipping_nzd"], 0.0)

    def test_free_prefix_vs_bogo(self) -> None:
        free_res = parse_prices("Free: 100GB Cloud Storage for 1 Year")
        self.assertEqual(free_res["price_nzd"], 0.0)
        bogo_res = parse_prices("Buy 1 Get One Free Coffee $5.50")
        self.assertEqual(bogo_res["price_nzd"], 5.50)

    def test_was_price_and_computed_discount(self) -> None:
        res = parse_prices("Merino Jacket $120 (Was $240)")
        self.assertEqual(res["price_nzd"], 120.0)
        self.assertEqual(res["was_price_nzd"], 240.0)
        self.assertEqual(res["discount_pct"], 50.0)

    def test_detect_conditions_en_zh(self) -> None:
        conds = detect_conditions(
            "[Rebel Members] [Targeted] 20% off, min spend $50, code: SAVE20, 仅限门店, 需注册, 限量"
        )
        for expected in (
            "member_only",
            "targeted",
            "min_spend",
            "code_required",
            "in_store_only",
            "signup_required",
            "limited_stock",
        ):
            self.assertIn(expected, conds)

    def test_landed_price(self) -> None:
        ok = landed_price(item=100.0, shipping=10.0, tax=15.0, promo=5.0, cashback_pct=10.0, cashback_cap=8.0)
        self.assertEqual(ok["total_nzd"], 120.0)
        self.assertEqual(ok["cashback_nzd"], 8.0)
        missing = landed_price(item=100.0, shipping=None, tax=15.0)
        self.assertIsNone(missing["total_nzd"])
        self.assertIn("shipping", missing["note"])

    def test_unit_price(self) -> None:
        self.assertEqual(unit_price(5.0, "500g")["unit_price_nzd"], 1.0)
        self.assertEqual(unit_price(5.0, "500g")["unit"], "$/100g")
        self.assertEqual(unit_price(10.0, "1kg")["unit_price_nzd"], 1.0)
        self.assertEqual(unit_price(7.5, "750ml")["unit_price_nzd"], 1.0)
        self.assertEqual(unit_price(7.5, "750ml")["unit"], "$/100ml")
        self.assertEqual(unit_price(4.0, "2L")["unit_price_nzd"], 0.2)
        self.assertEqual(unit_price(12.0, "6 pack")["unit_price_nzd"], 2.0)
        self.assertEqual(unit_price(12.0, "6 pack")["unit"], "$/each")


class TestScoring(OfflineTestCase):
    def test_telecom_before_electronics(self) -> None:
        d = Deal(title="Travel eSIM 10GB Mobile Plan $15", source="test")
        self.assertEqual(classify_category(d), "telecom")

    def test_expired_scores_zero_and_filtered(self) -> None:
        expired_deal = Deal(title="Laptop $500 50% off", source="test", discount_pct=50.0, expired=True)
        good_deal = Deal(
            title="PB Tech SSD $80 (Was $160)",
            source="test",
            price_nzd=80.0,
            was_price_nzd=160.0,
            discount_pct=50.0,
            votes_pos=15,
        )
        ranked = rank([expired_deal, good_deal], min_score=45.0)
        self.assertEqual(len(ranked), 1)
        self.assertEqual(ranked[0].title, good_deal.title)
        self.assertEqual(expired_deal.score, 0.0)
        self.assertTrue(len(good_deal.score_reasons) > 0)

    def test_evergreen_and_shipping_penalties(self) -> None:
        d = Deal(
            title="Item $10 + $8 shipping",
            source="test",
            price_nzd=10.0,
            was_price_nzd=11.0,
            discount_pct=9.0,
            shipping_nzd=8.0,
        )
        score_deal(d, is_evergreen=True)
        joined = " ".join(d.score_reasons)
        self.assertIn("evergreen", joined)
        self.assertIn("shipping > 50%", joined)
        self.assertIn("small saving", joined)


class TestFetching(OfflineTestCase):
    def test_https_and_disallowed_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fetcher = PoliteFetcher(home_dir=Path(tmp))
            with self.assertRaises(FetchError):
                fetcher.fetch("http://www.cheapies.nz/deals/feed", "test")
            with self.assertRaises(FetchError):
                fetcher.fetch("https://www.cheapies.nz/goto/123", "test")
            with self.assertRaises(FetchError):
                fetcher.fetch("https://www.cheapies.nz/search?q=tv", "test")

    def test_circuit_breaker_on_403(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fetcher = PoliteFetcher(home_dir=Path(tmp))
            err = urllib.error.HTTPError("https://example.com", 403, "Forbidden", {}, None)
            with patch.object(fetcher, "_check_robots", return_value=True), patch(
                "urllib.request.urlopen", side_effect=err
            ):
                with self.assertRaises(FetchError):
                    fetcher.fetch("https://example.com/feed", "test_src")
            state = json.loads((Path(tmp) / "fetcher_state.json").read_text(encoding="utf-8"))
            self.assertIn("test_src", state["circuit_broken"])


class TestSourcesAndHistory(OfflineTestCase):
    def test_parse_cheapies_rss_synthetic(self) -> None:
        xml = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0" xmlns:ozb="http://www.ozbargain.com.au">
          <channel>
            <item>
              <title>Whittaker's Chocolate $4.50 (Was $6.50) Delivered</title>
              <link>https://www.cheapies.nz/node/99999</link>
              <pubDate>Sun, 13 Dec 2026 01:00:00 +0000</pubDate>
              <description>Great snack deal</description>
              <ozb:meta votes-pos="12" votes-neg="1" url="https://img.example.com/a.jpg" link="https://www.cheapies.nz/goto/99999" />
            </item>
          </channel>
        </rss>"""
        deals = parse_cheapies_rss(xml)
        self.assertEqual(len(deals), 1)
        d = deals[0]
        self.assertEqual(d.deal_url, "https://www.cheapies.nz/node/99999")
        self.assertIsNone(d.merchant_url)
        self.assertEqual(d.votes_pos, 12)
        self.assertEqual(d.votes_neg, 1)
        self.assertEqual(d.price_nzd, 4.5)

    def test_parse_mbie_csv(self) -> None:
        csv_text = (
            "Week_ending,Fuel_Type,Retail_Price_NZD_cents\n"
            "2026-11-15,91 Octane,265.0\n"
            "2026-11-22,91 Octane,262.0\n"
            "2026-11-29,91 Octane,260.0\n"
            "2026-12-06,91 Octane,258.0\n"
            "2026-12-13,91 Octane,255.0\n"
        )
        res = parse_mbie_csv(csv_text)
        self.assertEqual(res["week_ending"], "2026-12-13")
        self.assertIn("CC BY 4.0", res["attribution"])
        self.assertEqual(res["fuels"][0]["price_nzd_per_l"], 2.55)
        self.assertEqual(res["fuels"][0]["change_4w_nzd"], -0.1)

    def test_history_and_privacy_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = HistoryStore(home_dir=Path(tmp))
            for i in range(15):
                day = (datetime.now(timezone.utc) - timedelta(days=i)).isoformat()
                store.record_observation("whittakers-250g", "Whittakers", 5.0, "test", observed_at=day)
            low = store.observed_low("whittakers-250g", days=30)
            self.assertIsNotNone(low)
            self.assertEqual(low["label"], "lowest observed in last 30 days")
            self.assertTrue(store.is_evergreen("whittakers-250g"))

            store.watch_add("Choc", ["whittaker"], target_price_nzd=5.0)
            matches = store.watch_matches([Deal(title="Whittaker's 250g $4.50", source="test", price_nzd=4.5)])
            self.assertEqual(len(matches), 1)
            self.assertTrue(store.delete_all())
            self.assertFalse(Path(tmp).exists())

    def test_digest_single_feed_failure_warns_only(self) -> None:
        xml = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0" xmlns:ozb="http://www.ozbargain.com.au">
          <channel>
            <item>
              <title>PB Tech Monitor $200 (Was $400) Delivered</title>
              <link>https://www.cheapies.nz/node/10001</link>
              <ozb:meta votes-pos="20" votes-neg="0" />
            </item>
          </channel>
        </rss>"""

        def fake_fetch(feed: str, fetcher=None):
            if feed == "fuel":
                raise FetchError("simulated failure")
            return parse_cheapies_rss(xml, source_name=f"cheapies:{feed}")

        with tempfile.TemporaryDirectory() as tmp:
            store = HistoryStore(home_dir=Path(tmp))
            with patch("nz_savings.cli.fetch_cheapies_feed", side_effect=fake_fetch):
                res = build_digest(store=store)
            self.assertEqual(len(res["warnings"]), 1)
            self.assertEqual(len(res["top_deals"]), 1)

    def test_cli_unit_price(self) -> None:
        buf = io.StringIO()
        with patch("sys.stdout", buf):
            rc = main(["unit-price", "--price", "5", "--qty", "500g", "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["unit_price_nzd"], 1.0)


class TestRound2Fixes(unittest.TestCase):
    def test_goto_link_and_ozb_meta_url_sanitization(self) -> None:
        xml = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0" xmlns:ozb="https://www.ozbargain.com.au">
          <channel>
            <item>
              <title>Goto Link + Image Meta</title>
              <link>https://www.cheapies.nz/goto/12345</link>
              <ozb:meta url="https://files.cheapies.nz/deals/abc.png" votes-pos="5" votes-neg="0" />
            </item>
            <item>
              <title>Node Link + External Merchant</title>
              <link>https://www.cheapies.nz/node/99999</link>
              <ozb:meta url="https://www.pbtech.co.nz/product/123" votes-pos="5" votes-neg="0" />
            </item>
          </channel>
        </rss>"""
        deals = parse_cheapies_rss(xml)
        self.assertEqual(len(deals), 2)
        self.assertIsNone(deals[0].deal_url)
        self.assertIsNone(deals[0].merchant_url)
        self.assertEqual(deals[1].deal_url, "https://www.cheapies.nz/node/99999")
        self.assertEqual(deals[1].merchant_url, "https://www.pbtech.co.nz/product/123")

    def test_pricing_counterexamples(self) -> None:
        p1 = parse_prices("50% off when you spend $100")
        self.assertIsNone(p1["price_nzd"])
        self.assertEqual(p1["discount_pct"], 50.0)

        p2 = parse_prices("Save $150 cashback on $999 laptop")
        self.assertEqual(p2["price_nzd"], 999.0)

        p3 = parse_prices("$20 off $100 spend")
        self.assertIsNone(p3["price_nzd"])

        p4 = parse_prices("50% off when you spend $100 item $5")
        self.assertEqual(p4["price_nzd"], 5.0)
        self.assertEqual(p4["discount_pct"], 50.0)

    def test_existing_home_dir_permissions_not_modified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            existing_home = Path(tmp) / "existing_home"
            existing_home.mkdir(mode=0o755)
            os.chmod(existing_home, 0o755)

            store = HistoryStore(home_dir=existing_home)
            store.watch_add("milk", ["milk"])
            fetcher = PoliteFetcher(home_dir=existing_home)
            fetcher._ensure_dirs()

            self.assertEqual(existing_home.stat().st_mode & 0o777, 0o755)
            self.assertEqual(fetcher.cache_dir.stat().st_mode & 0o777, 0o700)

    def test_no_price_or_discount_capped_at_35(self) -> None:
        d = Deal(
            title="Some vague discussion post",
            source="cheapies:deals",
            votes_pos=100,
            votes_neg=0,
        )
        score_deal(d)
        self.assertLessEqual(d.score or 0.0, 35.0)
        self.assertEqual(rank([d], min_score=45.0), [])

    def test_digest_records_history_and_applies_evergreen(self) -> None:
        from datetime import datetime, timedelta, timezone

        xml = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0" xmlns:ozb="https://www.ozbargain.com.au">
          <channel>
            <item>
              <title>Evergreen Widget $19.99 (Was $40)</title>
              <link>https://www.cheapies.nz/node/777</link>
              <ozb:meta votes-pos="10" votes-neg="0" />
            </item>
          </channel>
        </rss>"""

        def fake_fetch(feed: str, fetcher=None):
            if feed == "deals":
                return parse_cheapies_rss(xml, source_name="cheapies:deals")
            return []

        with tempfile.TemporaryDirectory() as tmp:
            store = HistoryStore(home_dir=Path(tmp))
            now = datetime.now(timezone.utc)
            for i in range(14):
                store.record_observation(
                    item_key="https://www.cheapies.nz/node/777",
                    title="Evergreen Widget $19.99 (Was $40)",
                    price_nzd=19.99,
                    source="cheapies:deals",
                    observed_at=(now - timedelta(days=i)).isoformat(),
                )
            with patch("nz_savings.cli.fetch_cheapies_feed", side_effect=fake_fetch):
                res = build_digest(store=store, min_score=0.0)
            self.assertEqual(len(res["top_deals"]), 1)
            reasons = " ".join(res["top_deals"][0].score_reasons)
            self.assertIn("evergreen", reasons)

    def test_robots_txt_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fetcher = PoliteFetcher(home_dir=Path(tmp))
            with patch("urllib.request.urlopen", side_effect=OSError("network down")):
                with self.assertRaises(FetchError):
                    fetcher.fetch("https://www.cheapies.nz/deals/feed", source="cheapies:deals")

    def test_home_dir_permissions_0700(self) -> None:
        import os
        import stat

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nz_home"
            store = HistoryStore(home_dir=target)
            store.record_observation("k1", "Item", 10.0, "test")
            fetcher = PoliteFetcher(home_dir=target)
            fetcher._ensure_dirs()
            mode_home = stat.S_IMODE(os.stat(target).st_mode)
            mode_cache = stat.S_IMODE(os.stat(target / "cache").st_mode)
            self.assertEqual(mode_home, 0o700)
            self.assertEqual(mode_cache, 0o700)


class TestReviewRules20261219(OfflineTestCase):
    """Rules adopted from the 2026-12-19 observation review."""

    def test_expiry_never_inferred_and_labelled_unknown(self) -> None:
        xml = """<rss><channel><item><title>Widget $10 (50% off)</title>
        <link>https://www.cheapies.nz/node/1</link>
        <pubDate>Fri, 18 Dec 2026 00:00:00 GMT</pubDate>
        <description>Great deal, ends soon!</description></item></channel></rss>"""
        deal = parse_cheapies_rss(xml)[0]
        self.assertIsNone(deal.expires_at)
        self.assertIsNone(deal.expires_source)
        self.assertIn("截止日未知", deal.expiry_label)
        self.assertEqual(deal.verification_level, "feed_only")

    def test_expiry_provenance_and_kind_from_feed(self) -> None:
        xml = """<rss xmlns:ozb="https://www.cheapies.nz"><channel><item>
        <title>Free check with code FREECHECK</title>
        <link>https://www.cheapies.nz/node/2</link>
        <description>Book by Friday at 9 participating workshops. Points valid for 14 days. Limit 1 per customer.</description>
        <ozb:meta votes-pos="10" votes-neg="0" expiry="2027-01-01T00:00:00Z" expired="0"/>
        </item></channel></rss>"""
        deal = parse_cheapies_rss(xml)[0]
        self.assertEqual(deal.expires_source, "feed")
        self.assertEqual(deal.expiry_kind, "booking")
        self.assertIn("预约截止", deal.expiry_label)
        self.assertEqual(deal.promo_code, "FREECHECK")
        self.assertIn("participating", deal.participating_locations or "")
        self.assertIn("14 days", deal.benefit_validity or "")
        self.assertIn("per customer", deal.per_customer_limit or "")
        self.assertEqual(deal.verification_level, "code_unverified")

    def test_app_only_login_required_conditions_and_penalties(self) -> None:
        conds = detect_conditions("App only deal, log in required to see price")
        self.assertIn("app_only", conds)
        self.assertIn("login_required", conds)
        base = Deal(title="Widget", source="t", price_nzd=10.0, discount_pct=50.0)
        gated = Deal(
            title="Widget", source="t", price_nzd=10.0, discount_pct=50.0,
            conditions=["app_only", "login_required"],
        )
        self.assertEqual(score_deal(base).score - score_deal(gated).score, 12.0)

    def test_refresh_board_drops_newly_expired(self) -> None:
        boarded = Deal(title="A", source="t", deal_url="https://www.cheapies.nz/node/3", price_nzd=5.0)
        fresh = Deal(title="A", source="t", deal_url="https://www.cheapies.nz/node/3", expired=True)
        self.assertEqual(refresh_board([boarded], [fresh]), [])
        # Merchant still lists it: kept, but flagged expired/status-unknown.
        boarded2 = Deal(
            title="A", source="t", deal_url="https://www.cheapies.nz/node/3",
            price_nzd=5.0, merchant_still_listed=True,
        )
        kept = refresh_board([boarded2], [fresh])
        self.assertEqual(len(kept), 1)
        self.assertTrue(kept[0].is_expired)

    def test_history_review_filters_expired_and_undated(self) -> None:
        live = Deal(title="live", source="t", expires_at="2999-01-01T00:00:00+00:00")
        expired = Deal(title="old", source="t", expired=True)
        undated = Deal(title="undated", source="t")
        reverified = Deal(title="reverified", source="t", reverified_live=True)
        kept, filtered = filter_history_review([live, expired, undated, reverified])
        self.assertEqual([d.title for d in kept], ["live", "reverified"])
        self.assertEqual(filtered, 2)

    def test_mbie_status_absent_and_stale(self) -> None:
        self.assertIn("缺席", mbie_fuel_status(None))
        stale = {"week_ending": "2026-12-04", "fuels": []}
        self.assertIn("上次数据截至 2026-12-04", mbie_fuel_status(stale, today="2026-12-19"))
        fresh = {"week_ending": "2026-12-16", "fuels": []}
        self.assertIn("2026-12-16", mbie_fuel_status(fresh, today="2026-12-19"))

    def test_no_automated_mbie_fetch_path(self) -> None:
        import nz_savings.sources as sources

        self.assertFalse(hasattr(sources, "fetch_mbie_fuel"))
        self.assertFalse(hasattr(sources, "find_mbie_csv_url"))

    def test_expiry_kind_and_details_unknown_stay_none(self) -> None:
        self.assertIsNone(detect_expiry_kind("sale ends soon"))
        details = extract_condition_details("plain deal, no conditions stated")
        self.assertTrue(all(v is None for v in details.values()))


if __name__ == "__main__":
    unittest.main()
