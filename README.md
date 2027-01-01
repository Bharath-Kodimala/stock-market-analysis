# 🗞️ Stock Market Analysis

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Static site](https://img.shields.io/badge/site-static-2f6f52)
![Market](https://img.shields.io/badge/market-India-d88a38)

**The Market Ledger** is a quiet, newspaper-inspired snapshot of India's stock market. It shows selected market indices and NSE-listed companies, with daily changes presented in a simple, readable layout.

> 📌 This project is for learning and information only. It is not investment advice.

## ✨ What it shows

- **Three indices:** NIFTY 50, NIFTY BANK, and S&P BSE SENSEX.
- **Eight selected stocks:** Reliance Industries, TCS, HDFC Bank, Infosys, ICICI Bank, SBI, ITC, and Larsen & Toubro.
- **Sector heat map:** compares the equal-weighted average daily change of tracked companies grouped into five sectors.
- **A simple daily snapshot:** latest available price, change, and percentage change.
- **A responsive newspaper-style page:** designed to work on desktop and mobile.
- **Automatic data refresh:** GitHub Actions fetches data on weekdays; you can also run it yourself.

## 🔄 How the data gets to the page

```text
Yahoo Finance
     ↓
Python fetcher: scripts/fetch_market_data.py
     ↓
data/market.json
     ↓
The page: index.html + app.js + styles.css
```

1. The Python script requests quote data for the indices and stocks listed in the script.
2. It calculates the price change and percentage change from the previous close.
3. It saves the result and the update time to `data/market.json`.
4. The web page reads that JSON file and displays the index cards, sector heat map, and stock movers.
5. On GitHub, a scheduled Action runs the same script and commits the refreshed JSON file.

The sector heat map shows the **equal-weighted average daily percentage change** of the selected companies assigned to each sector. It is not a market-cap-weighted sector return or an official sector index. The page displays the **latest available snapshot**; it is not a real-time trading terminal or a long-term historical analysis tool.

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

Edit the `INDICES` and `STOCKS` lists near the top of `scripts/fetch_market_data.py`. Each stock entry has a display `name`, Yahoo Finance `symbol`, and `sector`. Indian NSE-listed symbols commonly end in `.NS`; check the symbol on Yahoo Finance before adding it. Assign a sector to each stock for it to appear in the heat map. The page separates the five largest percentage gainers and decliners from the configured stock list.

### Project map

| File | Purpose |
| --- | --- |
| `index.html` | Page content and layout structure |
| `styles.css` | Colors, typography, newspaper-inspired styling, and responsive layout |
| `app.js` | Loads market JSON and renders indices and stock movers |
| `data/market.json` | Latest generated market snapshot |
| `scripts/fetch_market_data.py` | Fetches quotes and writes the JSON snapshot |
| `.github/workflows/refresh-market-data.yml` | Scheduled and manual data-refresh workflow |

## 🧭 Troubleshooting

| What you see | What to try |
| --- | --- |
| The browser page is blank or data is missing | Start `python -m http.server 8000` from the project folder and open `http://localhost:8000`; don't open the HTML file directly. |
| The page says the data could not be loaded | Check that `data/market.json` exists, then run the fetch script and reload the page. |
| The fetch script reports a quote or network error | Try again later. The external data source may be unavailable, may not have a quote for a symbol, or may limit requests. |
| The scheduled Action fails while pushing | Check the repository's **Settings → Actions → General → Workflow permissions** and allow read/write access. |
| The Pages URL is not available yet | Confirm Pages is set to `main` and `/(root)`; the first publish can take a few minutes. |

## ⚠️ Data and disclaimer

Market data comes from Yahoo Finance's public chart endpoint. It may be delayed, incomplete, unavailable, or inaccurate, and the upstream service may change access at any time. This project is an educational display, not financial advice or a recommendation to buy or sell any security. Verify information with a trusted source before making financial decisions.
