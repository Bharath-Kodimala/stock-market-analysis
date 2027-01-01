import unittest
from datetime import date
from unittest.mock import patch

from scripts.fetch_market_data import (
    add_latest_share_prices,
    parse_corporate_action_type,
    parse_nse_corporate_actions,
)


class CorporateActionTests(unittest.TestCase):
    def test_classifies_dividends_splits_and_bonuses(self):
        self.assertEqual(parse_corporate_action_type("Interim Dividend - Rs 6/- Per Share"), "Dividend")
        self.assertEqual(
            parse_corporate_action_type("Face Value Split (Sub-Division) - From Rs 10 To Rs 5"),
            "Stock split",
        )
        self.assertEqual(parse_corporate_action_type("Bonus 1:1"), "Bonus")
        self.assertIsNone(parse_corporate_action_type("Buy Back"))

    def test_only_returns_in_window_supported_actions_with_sector_tags(self):
        records = [
            {
                "comp": "Future Foods Limited",
                "symbol": "FUTUREFOOD",
                "exDate": "15-Feb-2027",
                "recDate": "16-Feb-2027",
                "subject": "Interim Dividend - Rs 2/- Per Share",
                "ind": "-",
            },
            {
                "comp": "Future Industries Limited",
                "symbol": "FUTUREIND",
                "exDate": "20-Mar-2027",
                "recDate": "21-Mar-2027",
                "subject": "Face Value Split (Sub-Division) - From Rs 10 To Rs 2",
                "ind": "-",
            },
            {
                "comp": "Future Holdings Limited",
                "symbol": "FUTUREHOLD",
                "exDate": "01-Apr-2027",
                "recDate": "02-Apr-2027",
                "subject": "Bonus 1:1",
                "ind": "-",
            },
            {
                "comp": "Past Company Limited",
                "symbol": "PAST",
                "exDate": "31-Dec-2026",
                "recDate": "31-Dec-2026",
                "subject": "Final Dividend",
                "ind": "-",
            },
            {
                "comp": "Buyback Company Limited",
                "symbol": "BUYBACK",
                "exDate": "10-Feb-2027",
                "recDate": "10-Feb-2027",
                "subject": "Buy Back",
                "ind": "-",
            },
            {
                "comp": "Far Future Company Limited",
                "symbol": "FARFUTURE",
                "exDate": "01-Jul-2027",
                "recDate": "01-Jul-2027",
                "subject": "Bonus 1:1",
                "ind": "-",
            },
        ]
        industries = {
            "FUTUREFOOD": {
                "sector": "Food Products",
                "sector_url": "https://example.test/food",
                "source": "NSE index industry classification",
            }
        }

        actions = parse_nse_corporate_actions(records, date(2027, 1, 1), industries)

        self.assertEqual([action["symbol"] for action in actions], ["FUTUREFOOD", "FUTUREIND", "FUTUREHOLD"])
        self.assertEqual(actions[0]["type"], "Dividend")
        self.assertEqual(actions[0]["record_date"], "2027-02-16")
        self.assertEqual(actions[0]["sector"], "Food Products")
        self.assertEqual(actions[0]["sector_source"], "NSE index industry classification")
        self.assertEqual(actions[1]["type"], "Stock split")
        self.assertEqual(actions[2]["type"], "Bonus")
        self.assertEqual(actions[1]["sector"], "Industry not classified")

    def test_uses_nse_industry_when_index_classification_is_missing(self):
        records = [{
            "comp": "Example Limited",
            "symbol": "EXAMPLE",
            "exDate": "15-Feb-2027",
            "recDate": "15-Feb-2027",
            "subject": "Bonus 1:1",
            "ind": "Capital Goods",
        }]

        actions = parse_nse_corporate_actions(records, date(2027, 1, 1), {})

        self.assertEqual(actions[0]["sector"], "Capital Goods")
        self.assertEqual(actions[0]["sector_source"], "NSE corporate actions")

    def test_adds_latest_share_price_once_per_company(self):
        actions = [
            {"symbol": "IRCTC", "name": "Indian Railway Catering", "type": "Dividend"},
            {"symbol": "IRCTC", "name": "Indian Railway Catering", "type": "Bonus"},
        ]

        def fake_quote(item):
            self.assertEqual(item["symbol"], "IRCTC.NS")
            return {**item, "price": 427.25, "price_as_of": "2027-01-01T10:00:00+00:00"}

        with patch("scripts.fetch_market_data.fetch_quote", side_effect=fake_quote) as fetch_quote:
            enriched = add_latest_share_prices(actions)

        self.assertEqual(fetch_quote.call_count, 1)
        self.assertEqual([action["share_price"] for action in enriched], [427.25, 427.25])
        self.assertEqual(
            enriched[0]["share_price_as_of"],
            "2027-01-01T10:00:00+00:00",
        )


if __name__ == "__main__":
    unittest.main()
