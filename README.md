# Stock Market Analysis

A minimal, newspaper-inspired snapshot of India's stock market. The page presents market indices and a small set of widely followed stocks in a quiet, readable layout.

## Data

The project fetches public Yahoo Finance chart data for Indian market indices and equities. A GitHub Actions workflow refreshes the static data file hourly on weekdays from 09:30 to 15:30 India Standard Time and can also be run manually. Quotes may be delayed, and availability depends on the upstream source.

## Run locally

Open `index.html` in a browser. The page reads `data/market.json`; if no generated data is available yet, it shows an informative empty state.

To refresh the data locally:

```powershell
python scripts\fetch_market_data.py
```

## GitHub Pages

In the repository settings, enable GitHub Pages and select the `main` branch and `/ (root)` as the publishing source. The site is a static page and needs no build step.

The scheduled workflow commits refreshed data to the repository. You can trigger it from **Actions → Refresh market data → Run workflow**.

## Disclaimer

This project is for informational and educational use only. Market information may be delayed, incomplete, or inaccurate. It is not investment advice.
