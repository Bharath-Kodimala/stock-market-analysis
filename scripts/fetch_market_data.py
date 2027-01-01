import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "market.json"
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

    change = price - previous_close
    return {
        **item,
        "price": round(price, 2),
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


def main():
    indices = [fetch_quote(item) for item in INDICES]
    stocks = [fetch_quote(item) for item in STOCKS]
    sectors, sector_timestamp = fetch_sector_indices()
    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "NSE India and Yahoo Finance",
        "sector_data_as_of": sector_timestamp,
        "indices": indices,
        "sectors": sectors,
        "stocks": stocks,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(indices)} market indices, {len(sectors)} sector indices, and {len(stocks)} stocks to {OUTPUT}")


if __name__ == "__main__":
    main()
