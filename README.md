# 🗞️ Stock Market Analysis

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Static site](https://img.shields.io/badge/site-static-2f6f52)
![Market](https://img.shields.io/badge/market-India-d88a38)

**The Market Ledger** is a quiet, newspaper-inspired snapshot of India's stock market. It shows selected market indices and NSE-listed companies, with daily changes presented in a simple, readable layout.

> 📌 This project is for learning and information only. It is not investment advice.

## ✨ What it shows

- **Three indices:** NIFTY 50, NIFTY BANK, and S&P BSE SENSEX.
- **Eight selected stocks:** Reliance Industries, TCS, HDFC Bank, Infosys, ICICI Bank, SBI, ITC, and Larsen & Toubro.
- **Sector heat map:** shows all 33 configured NSE sector and industry index daily changes, including related sub-sector and market-segment indices.
- **IPO calendar:** upcoming and currently open Mainboard and SME IPOs, with sector tags, dates, price band, issue size, lot size, and source links.
- **Corporate-actions calendar:** upcoming NSE dividends, stock splits, and bonus issues, with latest available share prices, ex-dates, record dates, action descriptions, and industry tags.
- **A simple daily snapshot:** latest available price, change, and percentage change.
- **A responsive newspaper-style page:** designed to work on desktop and mobile.
- **Automatic data refresh:** GitHub Actions fetches data on weekdays; you can also run it yourself.

## 🔄 How the data gets to the page

```text
NSE India indices & corporate actions   Yahoo Finance   IPO Watch
                     \                    |              /
                      \                   |             /
                       Python fetcher: scripts/fetch_market_data.py
     ↓
data/market.json
     ↓
The page: index.html + app.js + styles.css
```

1. The Python script reads official indices and upcoming dividend, split, and bonus announcements from NSE India.
2. It adds company industry tags from Nifty Indices' published Nifty 500 industry file, with a Screener company classification fallback when a symbol is not in that file.
3. It fetches latest available share prices for announced corporate-action companies and watchlist quotes from Yahoo Finance, and upcoming/open IPOs from IPO Watch.
4. It saves the data and update time to `data/market.json`.
5. The web page reads the JSON file and displays the benchmarks, heat map, IPO calendar, corporate actions, and stock movers.
6. On GitHub, a scheduled Action runs the same script and commits the refreshed JSON file.

The heat map uses official NSE index changes, not averages of the eight watchlist stocks. It includes sector, industry, and related sub-sector indices; some overlap in their constituents and should not be treated as independent sectors. Corporate actions are upcoming NSE announcements for the next six months, filtered to dividends, stock splits, and bonus issues. Their share prices are the latest available Yahoo Finance quotes, not the price on the ex-date. Industry classifications come from Nifty Indices' Nifty 500 file or Screener; a tag is shown as unclassified if neither source provides one. IPO dates and offer details come from IPO Watch, with links to each source detail page; verify them against exchange notices and offer documents. The page displays the **latest available snapshot**; it is not a real-time trading terminal or a long-term historical analysis tool.

## 🚀 Run it on your computer

### 1. Get the project

You need Git and Python 3.12 or later.

```powershell
git clone https://github.com/Bharath-Kodimala/stock-market-analysis.git
cd stock-market-analysis
python --version
```

### 2. Start a local web server

Serve the project folder instead of opening `index.html` directly. The page loads its JSON data with `fetch()`, which browsers generally block when a page is opened as a local `file://` URL.

```powershell
python -m http.server 8000
```

Open **http://localhost:8000** in your browser. Keep the terminal running while you use the page.

### 3. Refresh quotes yourself (optional)

Open a second terminal in the project folder and run:

```powershell
python scripts\fetch_market_data.py
```

When it finishes, refresh the browser page to see the new snapshot. The script uses Python's standard library; no extra packages or API key are needed.

Run the IPO and corporate-action parsing tests with:

```powershell
python -m unittest discover -s tests -v
```

## 🤖 Automatic refresh with GitHub Actions

The workflow lives in `.github/workflows/refresh-market-data.yml`.

- **Schedule:** weekdays, once an hour from **09:30 to 15:30 India Standard Time**.
- **Run it manually:** open the repository's **Actions** tab → **Refresh market data** → **Run workflow**.
- **What it does:** checks out the project, sets up Python, fetches quotes, and commits `data/market.json` if the file changed.
- **Credentials:** it uses GitHub's built-in workflow token; no market-data secret is configured. The workflow requests `contents: write` permission so it can commit the updated JSON.

⏱️ GitHub scheduled workflows are not guaranteed to start at the exact minute. Runs can be delayed, and the upstream data provider may limit or change access.

### If the Action cannot push its update

In the repository, open **Settings → Actions → General → Workflow permissions** and allow **Read and write permissions**. Organization policies may control this setting.

## 🌐 Publish the page with GitHub Pages

1. Open the repository on GitHub and choose **Settings**.
2. Open **Pages** in the sidebar.
3. Under **Build and deployment**, choose **Deploy from a branch**.
4. Select branch **`main`** and folder **`/(root)`**, then choose **Save**.
5. After GitHub finishes publishing, open the Pages URL shown on that settings page.

The site needs no build step. After Pages is enabled, commits made by the refresh workflow update the published site along with its market data.

## 🛠️ Make it yours

### Change the indices or stocks

Edit the `INDICES`, `SECTOR_INDICES`, and `STOCKS` lists near the top of `scripts/fetch_market_data.py`. `SECTOR_INDICES` entries must match the `index` names returned by NSE's public indices endpoint. Stock entries use a display `name` and Yahoo Finance `symbol`; Indian NSE-listed symbols commonly end in `.NS`. The page separates the five largest percentage gainers and decliners from the configured stock list.

### Project map

| File | Purpose |
| --- | --- |
| `index.html` | Page content and layout structure |
| `styles.css` | Colors, typography, newspaper-inspired styling, and responsive layout |
| `app.js` | Loads market JSON and renders indices, IPOs, corporate actions, and stock movers |
| `data/market.json` | Latest generated market, sector, IPO, and corporate-action snapshot |
| `scripts/fetch_market_data.py` | Fetches NSE indices and corporate actions, industry tags, Yahoo quotes, and IPO details |
| `tests/test_ipo_data.py` | Focused tests for IPO parsing |
| `tests/test_corporate_actions.py` | Focused tests for upcoming action filtering and industry tags |
| `.github/workflows/refresh-market-data.yml` | Scheduled and manual data-refresh workflow |

## 🧭 Troubleshooting

| What you see | What to try |
| --- | --- |
| The browser page is blank or data is missing | Start `python -m http.server 8000` from the project folder and open `http://localhost:8000`; don't open the HTML file directly. |
| The page says the data could not be loaded | Check that `data/market.json` exists, then run the fetch script and reload the page. |
| The fetch script reports a quote or network error | Try again later. An upstream data source may be unavailable, may not have a quote, IPO detail, or industry tag, or may limit requests. |
| No upcoming IPOs are shown | The calendar only shows IPOs currently marked Upcoming or Open by IPO Watch; rerun the data refresh when the source has new announcements. |
| No corporate actions are shown | The calendar only lists announced NSE dividends, splits, and bonus issues with ex-dates in the next six months. |
| The scheduled Action fails while pushing | Check the repository's **Settings → Actions → General → Workflow permissions** and allow read/write access. |
| The Pages URL is not available yet | Confirm Pages is set to `main` and `/(root)`; the first publish can take a few minutes. |

## ⚠️ Data and disclaimer

Index and corporate-action data come from NSE India's public endpoints, industry classifications come from Nifty Indices' Nifty 500 file and Screener, watchlist and corporate-action share quotes come from Yahoo Finance's public chart endpoint, and IPO details come from IPO Watch. Quotes may be delayed, incomplete, unavailable, or inaccurate, and upstream pages can change. Verify corporate-action dates with exchange notices and IPO terms with the offer document. This project is an educational display, not financial advice or a recommendation to buy or sell any security.
