import concurrent.futures
import csv
import html.parser
import io
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "market.json"
IPO_LIST_URL = "https://ipowatch.in/upcoming-ipo-list/"
IPO_BASE_URL = "https://ipowatch.in"
NSE_CORPORATE_ACTIONS_URL = "https://www.nseindia.com/api/corporates-corporateActions"
NIFTY500_INDUSTRIES_URL = (
    "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv"
)
SCREENER_BASE_URL = "https://www.screener.in"
CORPORATE_ACTION_LOOKAHEAD_DAYS = 180
INDICES = [
    {"name": "NIFTY 50", "symbol": "^NSEI"},
    {"name": "NIFTY BANK", "symbol": "^NSEBANK"},
    {"name": "S&P BSE SENSEX", "symbol": "^BSESN"},
]
SECTOR_INDICES = [
    {"name": "Auto", "index": "NIFTY AUTO"},
    {"name": "Bank", "index": "NIFTY BANK"},
    {"name": "Energy", "index": "NIFTY ENERGY"},
    {"name": "Financial services", "index": "NIFTY FINANCIAL SERVICES"},
    {"name": "Financial services 25/50", "index": "NIFTY FINANCIAL SERVICES 25/50"},
    {"name": "Financial services ex-bank", "index": "NIFTY FINANCIAL SERVICES EX-BANK"},
    {"name": "FMCG", "index": "NIFTY FMCG"},
    {"name": "IT", "index": "NIFTY IT"},
    {"name": "Media", "index": "NIFTY MEDIA"},
    {"name": "Metal", "index": "NIFTY METAL"},
    {"name": "Pharma", "index": "NIFTY PHARMA"},
    {"name": "PSU Bank", "index": "NIFTY PSU BANK"},
    {"name": "Private Bank", "index": "NIFTY PRIVATE BANK"},
    {"name": "Realty", "index": "NIFTY REALTY"},
    {"name": "Oil & Gas", "index": "NIFTY OIL & GAS"},
    {"name": "Healthcare", "index": "NIFTY HEALTHCARE INDEX"},
    {"name": "Consumer durables", "index": "NIFTY CONSUMER DURABLES"},
    {"name": "Services sector", "index": "NIFTY SERVICES SECTOR"},
    {"name": "MidSmall financial services", "index": "NIFTY MIDSMALL FINANCIAL SERVICES"},
    {"name": "MidSmall healthcare", "index": "NIFTY MIDSMALL HEALTHCARE"},
    {"name": "EV & new-age automotive", "index": "NIFTY EV & NEW AGE AUTOMOTIVE"},
    {"name": "REITs & Realty", "index": "NIFTY REITS & REALTY"},
    {"name": "NIFTY500 Healthcare", "index": "NIFTY500 HEALTHCARE"},
    {"name": "MidSmall IT & Telecom", "index": "NIFTY MIDSMALL IT & TELECOM"},
    {"name": "Chemicals", "index": "NIFTY CHEMICALS"},
    {"name": "Capital markets", "index": "NIFTY CAPITAL MARKETS"},
    {"name": "Mobility", "index": "NIFTY MOBILITY"},
    {"name": "Non-cyclical consumer", "index": "NIFTY NON-CYCLICAL CONSUMER"},
    {"name": "Transportation & logistics", "index": "NIFTY TRANSPORTATION & LOGISTICS"},
    {"name": "Infrastructure", "index": "NIFTY INFRASTRUCTURE"},
    {"name": "Commodities", "index": "NIFTY COMMODITIES"},
    {"name": "India digital", "index": "NIFTY INDIA DIGITAL"},
    {"name": "India infrastructure & logistics", "index": "NIFTY INDIA INFRASTRUCTURE & LOGISTICS"},
]
STOCKS = [
    {"name": "Reliance Industries", "symbol": "RELIANCE.NS"},
    {"name": "Tata Consultancy Services", "symbol": "TCS.NS"},
    {"name": "HDFC Bank", "symbol": "HDFCBANK.NS"},
    {"name": "Infosys", "symbol": "INFY.NS"},
    {"name": "ICICI Bank", "symbol": "ICICIBANK.NS"},
    {"name": "State Bank of India", "symbol": "SBIN.NS"},
    {"name": "ITC", "symbol": "ITC.NS"},
    {"name": "Larsen & Toubro", "symbol": "LT.NS"},
]


def fetch_quote(item):
    symbol = urllib.parse.quote(item["symbol"], safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=5d&interval=1d"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; MarketLedger/1.0)"},
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.load(response)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not fetch {item['symbol']}: {error}") from error

    result = payload.get("chart", {}).get("result")
    if not result:
        error = payload.get("chart", {}).get("error")
        raise RuntimeError(f"No quote returned for {item['symbol']}: {error}")

    meta = result[0]["meta"]
    price = meta.get("regularMarketPrice")
    previous_close = meta.get("chartPreviousClose", meta.get("previousClose"))
    if price is None or previous_close is None or previous_close == 0:
        raise RuntimeError(f"Quote is missing price data for {item['symbol']}")

    market_time = meta.get("regularMarketTime")
    price_as_of = (
        datetime.fromtimestamp(market_time, timezone.utc).isoformat()
        if isinstance(market_time, (int, float))
        else None
    )
    change = price - previous_close
    return {
        **item,
        "price": round(price, 2),
        "price_as_of": price_as_of,
        "change": round(change, 2),
        "change_pct": round(change / previous_close * 100, 2),
    }


def fetch_sector_indices():
    url = "https://www.nseindia.com/api/allIndices"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.nseindia.com/market-data/live-market-indices",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.load(response)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not fetch NSE sector indices: {error}") from error

    records = payload.get("data")
    if not isinstance(records, list):
        raise RuntimeError("NSE returned an invalid index data format")

    by_name = {record.get("index"): record for record in records if record.get("index")}
    missing = [item["index"] for item in SECTOR_INDICES if item["index"] not in by_name]
    if missing:
        raise RuntimeError(f"NSE did not return configured sector indices: {', '.join(missing)}")

    sectors = []
    for item in SECTOR_INDICES:
        record = by_name[item["index"]]
        price = record.get("last")
        change = record.get("variation")
        change_pct = record.get("percentChange")
        if not all(isinstance(value, (int, float)) for value in (price, change, change_pct)):
            raise RuntimeError(f"NSE quote is missing numeric values for {item['index']}")

        sectors.append({
            "name": item["name"],
            "symbol": record.get("indexSymbol", item["index"]),
            "price": round(price, 2),
            "change": round(change, 2),
            "change_pct": round(change_pct, 2),
        })

    return sectors, payload.get("timestamp")


class IPOPageParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text_parts = []
        self.links = []
        self.active_link = None
        self.ignored_tags = []

    def handle_starttag(self, tag, attrs):
        if self.ignored_tags:
            return
        if tag in {"script", "style", "noscript"}:
            self.ignored_tags.append(tag)
            return
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.active_link = [href, []]

    def handle_endtag(self, tag):
        if self.ignored_tags:
            if tag == self.ignored_tags[-1]:
                self.ignored_tags.pop()
            return
        if tag == "a" and self.active_link:
            href, text_parts = self.active_link
            self.links.append((href, " ".join(text_parts).strip()))
            self.active_link = None

    def handle_data(self, data):
        if self.ignored_tags:
            return
        text = re.sub(r"\s+", " ", data).strip()
        if text:
            self.text_parts.append(text)
            if self.active_link:
                self.active_link[1].append(text)

    @property
    def text(self):
        return " ".join(self.text_parts)


def parse_upcoming_ipo_candidates(page_html):
    parser = IPOPageParser()
    parser.feed(page_html)
    if "upcoming ipo" not in parser.text.lower():
        raise RuntimeError("IPO Watch page did not contain the expected upcoming IPO listing")

    candidates = {}
    for href, link_text in parser.links:
        path = urllib.parse.urlparse(href).path
        if not re.fullmatch(r"/[a-z0-9-]+-ipo-details/?", path, re.IGNORECASE):
            continue

        status_match = re.search(r"(Upcoming|Open|Ongoing)\s*$", link_text, re.IGNORECASE)
        if not status_match:
            continue

        name = link_text[:status_match.start()].strip()
        name = re.sub(r"\s+IPO$", "", name, flags=re.IGNORECASE).strip()
        if not name:
            continue

        candidates[path] = {
            "name": name,
            "status": status_match.group(1).capitalize(),
            "source_url": urllib.parse.urljoin(IPO_BASE_URL, path),
        }

    return list(candidates.values())


def parse_ipo_date(value):
    if not value:
        return None
    for date_format in ("%d %b %Y", "%d-%b-%Y", "%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(value, date_format).date().isoformat()
        except ValueError:
            continue
    return None


def parse_ipo_details(page_html, candidate):
    parser = IPOPageParser()
    parser.feed(page_html)
    text = parser.text
    if not text or "IPO" not in text:
        raise RuntimeError(f"IPO Watch detail page is invalid for {candidate['name']}")

    sector = next(
        (label for href, label in parser.links if urllib.parse.urlparse(href).path.startswith("/sectors/") and label),
        "Not disclosed",
    )
    sector_link = next(
        (urllib.parse.urljoin(IPO_BASE_URL, href) for href, label in parser.links
         if urllib.parse.urlparse(href).path.startswith("/sectors/") and label == sector),
        None,
    )

    date_pattern = r"(\d{1,2}\s+[A-Za-z]{3}\s+\d{4})"
    date_range = re.search(
        rf"IPO Date\s*{date_pattern}\s*(?:to|[-–])\s*{date_pattern}",
        text,
        re.IGNORECASE,
    )
    if not date_range:
        date_range = re.search(
            rf"{date_pattern}\s*[-–]\s*{date_pattern}",
            text,
        )

    price_band_match = re.search(
        r"Price Band\s*₹?\s*([\d,.]+)\s*(?:-|–|to)\s*₹?\s*([\d,.]+)",
        text,
        re.IGNORECASE,
    )
    issue_size_match = re.search(
        r"(?:Total\s+)?Issue Size\s*(?:Approx\.?\s*)?₹?\s*([\d,.]+)\s*(Cr|Crore)",
        text,
        re.IGNORECASE,
    )
    lot_size_match = re.search(r"Lot Size\s*([\d,]+)\s*Shares?", text, re.IGNORECASE)
    minimum_match = re.search(r"Min(?:imum)? Investment\s*₹\s*([\d,]+)", text, re.IGNORECASE)
    listing_match = re.search(r"Listing Date\s*" + date_pattern, text, re.IGNORECASE)
    listing_at_match = re.search(
        r"Listing At\s*(NSE SME|BSE SME|BSE, NSE|NSE, BSE|NSE|BSE)",
        text,
        re.IGNORECASE,
    )
    allotment_match = re.search(
        r"allotment date of .+?\s+is\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})",
        text,
        re.IGNORECASE,
    )
    if not allotment_match:
        allotment_match = re.search(
            r"(?:Basis of Allotment|Allotment Date)\s*(?:PENDING\s*)?" + date_pattern,
            text,
            re.IGNORECASE,
        )
    issue_type_match = re.search(r"\b(Book[\s-]?Building|Fixed Price)\s+IPO\b", text, re.IGNORECASE)

    header = text[:text.lower().find("about company")] if "about company" in text.lower() else text[:500]
    board = "SME" if re.search(r"NSE Emerge|BSE SME|SME IPO", header, re.IGNORECASE) else "Mainboard"

    issue_size = None
    if issue_size_match:
        issue_size = f"₹{issue_size_match.group(1)} {issue_size_match.group(2)}"

    return {
        **candidate,
        "board": board,
        "sector": sector,
        "sector_url": sector_link,
        "open_date": parse_ipo_date(date_range.group(1)) if date_range else None,
        "close_date": parse_ipo_date(date_range.group(2)) if date_range else None,
        "price_band": (
            f"₹{price_band_match.group(1)} – ₹{price_band_match.group(2)}"
            if price_band_match else None
        ),
        "issue_size": issue_size,
        "lot_size": f"{int(lot_size_match.group(1).replace(',', '')):,} shares" if lot_size_match else None,
        "minimum_investment": f"₹{minimum_match.group(1)}" if minimum_match else None,
        "allotment_date": parse_ipo_date(allotment_match.group(1)) if allotment_match else None,
        "listing_date": parse_ipo_date(listing_match.group(1)) if listing_match else None,
        "listing_at": listing_at_match.group(1) if listing_at_match else None,
        "issue_type": issue_type_match.group(1).replace("-", " ").title() if issue_type_match else None,
    }


def fetch_ipo_detail(candidate):
    request = urllib.request.Request(
        candidate["source_url"],
        headers={"User-Agent": "Mozilla/5.0 (compatible; MarketLedger/1.0)", "Accept": "text/html"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            page_html = response.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError(f"Could not fetch IPO details for {candidate['name']}: {error}") from error

    return parse_ipo_details(page_html, candidate)


def fetch_upcoming_ipos():
    request = urllib.request.Request(
        IPO_LIST_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; MarketLedger/1.0)", "Accept": "text/html"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            page_html = response.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError(f"Could not fetch the IPO calendar: {error}") from error

    candidates = parse_upcoming_ipo_candidates(page_html)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        return list(executor.map(fetch_ipo_detail, candidates))


def parse_nse_corporate_actions(records, today, industries):
    actions = {}
    for record in records:
        purpose = record.get("subject") or ""
        action_type = parse_corporate_action_type(purpose)
        if not action_type:
            continue

        ex_date_text = record.get("exDate")
        try:
            ex_date = datetime.strptime(ex_date_text, "%d-%b-%Y").date()
        except (TypeError, ValueError):
            continue
        if not today <= ex_date <= today + timedelta(days=CORPORATE_ACTION_LOOKAHEAD_DAYS):
            continue

        symbol = record.get("symbol", "").strip().upper()
        if not symbol:
            continue
        industry = industries.get(symbol, {})
        sector = industry.get("sector")
        sector_source = industry.get("source")
        if not sector and record.get("ind") and record["ind"] != "-":
            sector = record["ind"]
            sector_source = "NSE corporate actions"
        event = {
            "name": record.get("comp") or symbol,
            "symbol": symbol,
            "type": action_type,
            "purpose": purpose,
            "ex_date": ex_date.isoformat(),
            "record_date": parse_ipo_date(record.get("recDate")),
            "sector": sector or "Industry not classified",
            "sector_url": industry.get("sector_url"),
            "sector_source": sector_source or "Classification unavailable",
            "source_url": "https://www.nseindia.com/companies-listing/corporate-filings-actions",
        }
        key = (symbol, event["type"], event["ex_date"], purpose)
        actions[key] = event

    return sorted(actions.values(), key=lambda event: (event["ex_date"], event["name"]))


def fetch_nifty_total_market_industries():
    request = urllib.request.Request(
        NIFTY500_INDUSTRIES_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; MarketLedger/1.0)", "Accept": "text/csv"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            content = response.read().decode("utf-8-sig")
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError(f"Could not fetch NSE index industry classifications: {error}") from error

    reader = csv.DictReader(io.StringIO(content))
    expected_columns = {"Symbol", "Industry"}
    if not reader.fieldnames or not expected_columns.issubset(reader.fieldnames):
        raise RuntimeError("NSE index industry file has an unexpected format")

    industries = {}
    for row in reader:
        symbol = row.get("Symbol", "").strip().upper()
        industry = row.get("Industry", "").strip()
        if symbol and industry:
            industries[symbol] = {
                "sector": industry,
                "sector_url": f"{SCREENER_BASE_URL}/company/{urllib.parse.quote(symbol)}/",
                "source": "Nifty 500 industry classification",
            }
    if not industries:
        raise RuntimeError("NSE index industry file did not contain any classifications")
    return industries


def fetch_screener_industry(symbol):
    url = f"{SCREENER_BASE_URL}/company/{urllib.parse.quote(symbol)}/"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; MarketLedger/1.0)", "Accept": "text/html"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            page_html = response.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError) as error:
        print(f"Warning: could not look up an industry tag for {symbol}: {error}")
        return {
            "sector": "Industry not classified",
            "sector_url": None,
            "source": "Classification unavailable",
        }

    parser = IPOPageParser()
    parser.feed(page_html)
    market_links = [
        (href, label)
        for href, label in parser.links
        if urllib.parse.urlparse(href).path.startswith("/market/") and label
    ]
    if market_links:
        href, label = market_links[0]
        return {
            "sector": label,
            "sector_url": urllib.parse.urljoin(SCREENER_BASE_URL, href),
            "source": "Screener company classification",
        }

    print(f"Warning: no industry classification was published for {symbol}")
    return {
        "sector": "Industry not classified",
        "sector_url": None,
        "source": "Classification unavailable",
    }


def fetch_industry_classifications(symbols):
    industries = fetch_nifty_total_market_industries()
    missing = sorted(set(symbols) - set(industries))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        fallback = dict(zip(missing, executor.map(fetch_screener_industry, missing)))
    industries.update(fallback)
    return industries


def fetch_upcoming_corporate_actions(today=None):
    today = today or date.today()
    end_date = today + timedelta(days=CORPORATE_ACTION_LOOKAHEAD_DAYS)
    query = urllib.parse.urlencode({
        "index": "equities",
        "from_date": today.strftime("%d-%m-%Y"),
        "to_date": end_date.strftime("%d-%m-%Y"),
    })
    request = urllib.request.Request(
        f"{NSE_CORPORATE_ACTIONS_URL}?{query}",
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.nseindia.com/companies-listing/corporate-filings-actions",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            records = json.load(response)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not fetch NSE corporate actions: {error}") from error
    if not isinstance(records, list):
        raise RuntimeError("NSE returned an invalid corporate-actions data format")
    if any(not isinstance(record, dict) for record in records):
        raise RuntimeError("NSE returned a malformed corporate-action record")

    symbols = {
        record.get("symbol", "").strip().upper()
        for record in records
        if isinstance(record, dict)
        and record.get("symbol")
        and parse_corporate_action_type(record.get("subject", ""))
    }
    industries = fetch_industry_classifications(symbols) if symbols else {}
    actions = parse_nse_corporate_actions(records, today, industries)
    return add_latest_share_prices(actions)


def add_latest_share_prices(actions):
    symbols = sorted({action["symbol"].upper() for action in actions})
    quote_requests = [
        {
            "name": next(action["name"] for action in actions if action["symbol"].upper() == symbol),
            "symbol": symbol if symbol.endswith(".NS") else f"{symbol}.NS",
        }
        for symbol in symbols
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        quotes = list(executor.map(fetch_quote, quote_requests))

    quotes_by_symbol = {quote["symbol"].removesuffix(".NS").upper(): quote for quote in quotes}
    return [
        {
            **action,
            "share_price": quotes_by_symbol[action["symbol"].upper()]["price"],
            "share_price_as_of": quotes_by_symbol[action["symbol"].upper()]["price_as_of"],
        }
        for action in actions
    ]


def parse_corporate_action_type(purpose):
    normalized_purpose = purpose.lower()
    if "dividend" in normalized_purpose:
        return "Dividend"
    if "bonus" in normalized_purpose:
        return "Bonus"
    if re.search(r"\bsplit\b|sub[\s-]*division", normalized_purpose):
        return "Stock split"
    return None


def main():
    indices = [fetch_quote(item) for item in INDICES]
    stocks = [fetch_quote(item) for item in STOCKS]
    sectors, sector_timestamp = fetch_sector_indices()
    ipos = fetch_upcoming_ipos()
    corporate_actions = fetch_upcoming_corporate_actions()
    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "NSE India, Yahoo Finance, IPO Watch, and Nifty Indices",
        "sector_data_as_of": sector_timestamp,
        "indices": indices,
        "sectors": sectors,
        "stocks": stocks,
        "ipos": ipos,
        "corporate_actions": corporate_actions,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(
        f"Wrote {len(indices)} market indices, {len(sectors)} sector indices, "
        f"{len(stocks)} stocks, {len(ipos)} upcoming/open IPOs, and "
        f"{len(corporate_actions)} upcoming corporate actions to {OUTPUT}"
    )


if __name__ == "__main__":
    main()
