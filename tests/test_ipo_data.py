import unittest

from scripts.fetch_market_data import parse_ipo_details, parse_upcoming_ipo_candidates


class IPOFeedTests(unittest.TestCase):
    def test_upcoming_candidates_excludes_closed_and_deduplicates(self):
        page = """
        <title>Upcoming IPO 2027</title>
        <a href="/future-company-ipo-details/"><span>Future Company</span><span>Upcoming</span></a>
        <a href="/open-company-ipo-details/">Open CompanyOpen</a>
        <a href="/past-company-ipo-details/">Past CompanyClosed</a>
        <a href="/future-company-ipo-details/">Future Company</a>
        """

        candidates = parse_upcoming_ipo_candidates(page)

        self.assertEqual(len(candidates), 2)
        self.assertEqual(candidates[0]["name"], "Future Company")
        self.assertEqual(candidates[0]["status"], "Upcoming")
        self.assertEqual(candidates[0]["source_url"], "https://ipowatch.in/future-company-ipo-details/")
        self.assertEqual(candidates[1]["name"], "Open Company")
        self.assertEqual(candidates[1]["status"], "Open")

    def test_detail_parser_extracts_sector_and_issue_terms(self):
        candidate = {
            "name": "Future Company",
            "status": "Upcoming",
            "source_url": "https://ipowatch.in/future-company-ipo-details/",
        }
        page = """
        <h1>Future Company IPO Details</h1>
        <p>NSE Emerge Upcoming</p>
        <a href="/sectors/aerospace-and-defence/">Aerospace &amp; Defence</a>
        <p>IPO Date 07 Jan 2027 to 11 Jan 2027</p>
        <p>Price Band ₹119.00 - ₹125.00</p>
        <p>Issue Size ₹42.05 Cr</p>
        <p>Lot Size 1,000 Shares</p>
        <p>Min Investment ₹2,50,000</p>
        <p>The allotment date of Future Company IPO is January 12, 2027.</p>
        <p>Basis of Allotment PENDING 13 Jan 2027</p>
        <p>Listing Date 14 Jan 2027</p>
        <p>Listing At NSE SME</p>
        <p>Bookbuilding IPO</p>
        <h2>About Company</h2>
        """

        ipo = parse_ipo_details(page, candidate)

        self.assertEqual(ipo["board"], "SME")
        self.assertEqual(ipo["sector"], "Aerospace & Defence")
        self.assertEqual(ipo["open_date"], "2027-01-07")
        self.assertEqual(ipo["close_date"], "2027-01-11")
        self.assertEqual(ipo["price_band"], "₹119.00 – ₹125.00")
        self.assertEqual(ipo["issue_size"], "₹42.05 Cr")
        self.assertEqual(ipo["lot_size"], "1,000 shares")
        self.assertEqual(ipo["minimum_investment"], "₹2,50,000")
        self.assertEqual(ipo["allotment_date"], "2027-01-12")
        self.assertEqual(ipo["listing_date"], "2027-01-14")
        self.assertEqual(ipo["listing_at"], "NSE SME")
        self.assertEqual(ipo["issue_type"], "Bookbuilding")


if __name__ == "__main__":
    unittest.main()
