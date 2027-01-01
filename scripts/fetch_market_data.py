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
STOCKS = [
    {"name": "Reliance Industries", "symbol": "RELIANCE.NS", "sector": "Energy"},
    {"name": "Tata Consultancy Services", "symbol": "TCS.NS", "sector": "Information technology"},
    {"name": "HDFC Bank", "symbol": "HDFCBANK.NS", "sector": "Financials"},
    {"name": "Infosys", "symbol": "INFY.NS", "sector": "Information technology"},
    {"name": "ICICI Bank", "symbol": "ICICIBANK.NS", "sector": "Financials"},
    {"name": "State Bank of India", "symbol": "SBIN.NS", "sector": "Financials"},
    {"name": "ITC", "symbol": "ITC.NS", "sector": "Consumer staples"},
    {"name": "Larsen & Toubro", "symbol": "LT.NS", "sector": "Industrials"},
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


def main():
    indices = [fetch_quote(item) for item in INDICES]
    stocks = [fetch_quote(item) for item in STOCKS]
    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "Yahoo Finance",
        "indices": indices,
        "stocks": stocks,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(indices)} indices and {len(stocks)} stocks to {OUTPUT}")


if __name__ == "__main__":
    main()
