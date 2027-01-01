const numberFormat = new Intl.NumberFormat("en-IN", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const dateFormat = new Intl.DateTimeFormat("en-IN", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "Asia/Kolkata",
});

const ipoDateFormat = new Intl.DateTimeFormat("en-IN", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

function formatPrice(value) {
  return numberFormat.format(value);
}

function formatIpoDate(value) {
  return value ? ipoDateFormat.format(new Date(`${value}T00:00:00Z`)) : "Not announced";
}

function setEmptyState(container, message) {
  const note = document.createElement("p");
  note.className = "empty-note";
  note.textContent = message;
  container.replaceChildren(note);
}

function renderIndices(indices) {
  const grid = document.querySelector("#indices-grid");
  if (!indices.length) {
    setEmptyState(grid, "Index readings are not available in the latest update.");
    return;
  }

  const cards = indices.map((index) => {
    const card = document.createElement("article");
    card.className = "index-card";

    const name = document.createElement("span");
    name.className = "index-name";
    name.textContent = index.name;

    const price = document.createElement("strong");
    price.className = "index-price";
    price.textContent = formatPrice(index.price);

    const change = document.createElement("span");
    const direction = index.change >= 0 ? "positive" : "negative";
    const sign = index.change > 0 ? "+" : "";
    change.className = `index-change ${direction}`;
    change.textContent = `${sign}${formatPrice(index.change)} (${sign}${index.change_pct.toFixed(2)}%)`;

    card.append(name, price, change);
    return card;
  });

  grid.replaceChildren(...cards);
}

function renderStockList(container, stocks) {
  if (!stocks.length) {
    setEmptyState(container, "No names to show in this part of the list.");
    return;
  }

  const rows = stocks.map((stock) => {
    const row = document.createElement("div");
    row.className = "stock-row";

    const identity = document.createElement("div");
    const name = document.createElement("span");
    name.className = "stock-name";
    name.textContent = stock.name;
    const symbol = document.createElement("span");
    symbol.className = "stock-symbol";
    symbol.textContent = stock.symbol;
    identity.append(name, symbol);

    const quote = document.createElement("div");
    quote.className = "stock-quote";
    quote.classList.add(stock.change_pct >= 0 ? "positive" : "negative");
    const sign = stock.change_pct > 0 ? "+" : "";
    quote.append(document.createTextNode(formatPrice(stock.price)));
    const change = document.createElement("span");
    change.textContent = `${sign}${stock.change_pct.toFixed(2)}%`;
    quote.append(change);

    row.append(identity, quote);
    return row;
  });

  container.replaceChildren(...rows);
}

function getHeatLevel(changePct) {
  const magnitude = Math.abs(changePct);
  if (magnitude < 0.1) return "flat";
  if (magnitude < 0.5) return "mild";
  if (magnitude < 1) return "moderate";
  return "strong";
}

function renderSectorHeatmap(sectors) {
  const grid = document.querySelector("#sectors-grid");
  if (!sectors.length) {
    setEmptyState(grid, "Sector readings are not available in the latest update.");
    return;
  }

  const cards = [...sectors].sort((a, b) => b.change_pct - a.change_pct).map((sector) => {
    const card = document.createElement("article");
    const direction = sector.change_pct >= 0 ? "positive" : "negative";
    const sign = sector.change_pct > 0 ? "+" : "";
    card.className = `sector-tile ${direction} heat-${getHeatLevel(sector.change_pct)}`;

    const heading = document.createElement("div");
    heading.className = "sector-heading";
    const name = document.createElement("h3");
    name.textContent = sector.name;
    const change = document.createElement("strong");
    change.className = "sector-change";
    change.textContent = `${sign}${sector.change_pct.toFixed(2)}%`;
    heading.append(name, change);

    const level = document.createElement("p");
    level.className = "sector-level";
    level.textContent = `${formatPrice(sector.price)} pts`;

    const points = document.createElement("span");
    points.className = "sector-points";
    const pointSign = sector.change > 0 ? "+" : "";
    points.textContent = `${pointSign}${formatPrice(sector.change)} points`;

    card.append(heading, level, points);
    return card;
  });

  grid.replaceChildren(...cards);
}

function renderIpos(ipos) {
  const container = document.querySelector("#ipo-list");
  if (!ipos.length) {
    setEmptyState(container, "No upcoming or currently open IPOs are listed by the source right now.");
    return;
  }

  const statusOrder = { Open: 0, Ongoing: 1, Upcoming: 2 };
  const cards = [...ipos].sort((a, b) => {
    const statusDifference = (statusOrder[a.status] ?? 3) - (statusOrder[b.status] ?? 3);
    if (statusDifference) return statusDifference;
    return (a.open_date || "9999-12-31").localeCompare(b.open_date || "9999-12-31");
  }).map((ipo) => {
    const card = document.createElement("article");
    card.className = "ipo-card";

    const top = document.createElement("div");
    top.className = "ipo-card-top";
    const title = document.createElement("h3");
    title.textContent = ipo.name;
    const status = document.createElement("span");
    status.className = `ipo-status ipo-status-${(ipo.status || "upcoming").toLowerCase()}`;
    status.textContent = ipo.status || "Upcoming";
    top.append(title, status);

    const tags = document.createElement("div");
    tags.className = "ipo-tags";
    const board = document.createElement("span");
    board.className = "ipo-board";
    board.textContent = ipo.board || "IPO";
    const sector = document.createElement(ipo.sector_url ? "a" : "span");
    sector.className = "ipo-sector";
    sector.textContent = ipo.sector || "Sector not reported";
    if (ipo.sector_url) {
      sector.href = ipo.sector_url;
      sector.target = "_blank";
      sector.rel = "noopener noreferrer";
    }
    tags.append(board, sector);

    const dates = document.createElement("p");
    dates.className = "ipo-date-range";
    dates.textContent = ipo.open_date || ipo.close_date
      ? `${formatIpoDate(ipo.open_date)} – ${formatIpoDate(ipo.close_date)}`
      : "Issue dates not announced";

    const details = document.createElement("div");
    details.className = "ipo-details";
    const fields = [
      ["Price band", ipo.price_band],
      ["Issue size", ipo.issue_size],
      ["Lot size", ipo.lot_size],
      ["Min. investment", ipo.minimum_investment],
      ["Allotment", formatIpoDate(ipo.allotment_date)],
      ["Listing", formatIpoDate(ipo.listing_date)],
      ["Listing at", ipo.listing_at],
      ["Issue type", ipo.issue_type],
    ];
    fields.forEach(([label, value]) => {
      const field = document.createElement("div");
      field.className = "ipo-detail";
      const fieldLabel = document.createElement("span");
      fieldLabel.textContent = label;
      const fieldValue = document.createElement("strong");
      fieldValue.textContent = value || "Not announced";
      field.append(fieldLabel, fieldValue);
      details.append(field);
    });

    const source = document.createElement("a");
    source.className = "ipo-source-link";
    source.href = ipo.source_url;
    source.target = "_blank";
    source.rel = "noopener noreferrer";
    source.textContent = "Full IPO details ↗";

    card.append(top, tags, dates, details, source);
    return card;
  });

  container.replaceChildren(...cards);
}

function renderCorporateActions(actions) {
  const container = document.querySelector("#corporate-actions-list");
  if (!actions.length) {
    setEmptyState(container, "No upcoming dividends, stock splits, or bonus issues are listed by NSE in the next six months.");
    return;
  }

  const cards = [...actions].sort((a, b) => a.ex_date.localeCompare(b.ex_date)).map((action) => {
    const card = document.createElement("article");
    card.className = "corporate-action-card";

    const header = document.createElement("div");
    header.className = "corporate-action-header";
    const title = document.createElement("h3");
    title.textContent = action.name;
    const type = document.createElement("span");
    type.className = `corporate-action-type corporate-action-${action.type.toLowerCase().replace(/\s+/g, "-")}`;
    type.textContent = action.type;
    header.append(title, type);

    const company = document.createElement("p");
    company.className = "corporate-action-symbol";
    company.textContent = action.symbol;

    const sector = document.createElement(action.sector_url ? "a" : "span");
    sector.className = "corporate-action-sector";
    sector.textContent = action.sector || "Industry not classified";
    sector.title = `Industry classification: ${action.sector_source || "source unavailable"}`;
    if (action.sector_url) {
      sector.href = action.sector_url;
      sector.target = "_blank";
      sector.rel = "noopener noreferrer";
    }

    const purpose = document.createElement("p");
    purpose.className = "corporate-action-purpose";
    purpose.textContent = action.purpose;

    const sharePrice = document.createElement("div");
    sharePrice.className = "corporate-action-share-price";
    const priceLabel = document.createElement("span");
    priceLabel.textContent = "Latest share price";
    const priceValue = document.createElement("strong");
    priceValue.textContent = typeof action.share_price === "number"
      ? `₹${formatPrice(action.share_price)}`
      : "Quote unavailable";
    sharePrice.append(priceLabel, priceValue);
    if (action.share_price_as_of) {
      const priceTime = document.createElement("small");
      priceTime.textContent = `As of ${dateFormat.format(new Date(action.share_price_as_of))} IST`;
      sharePrice.append(priceTime);
    }

    const dates = document.createElement("div");
    dates.className = "corporate-action-dates";
    [
      ["Ex-date", action.ex_date],
      ["Record date", action.record_date],
    ].forEach(([label, value]) => {
      const item = document.createElement("div");
      const itemLabel = document.createElement("span");
      itemLabel.textContent = label;
      const itemValue = document.createElement("strong");
      itemValue.textContent = formatIpoDate(value);
      item.append(itemLabel, itemValue);
      dates.append(item);
    });

    const source = document.createElement("a");
    source.className = "corporate-action-source";
    source.href = action.source_url;
    source.target = "_blank";
    source.rel = "noopener noreferrer";
    source.textContent = "NSE announcement ↗";

    card.append(header, company, sector, purpose, sharePrice, dates, source);
    return card;
  });

  container.replaceChildren(...cards);
}

async function loadMarketData() {
  const status = document.querySelector("#data-status");
  try {
    const response = await fetch("data/market.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`Market data request failed with status ${response.status}`);
    }

    const data = await response.json();
    if (
      !Array.isArray(data.indices)
      || !Array.isArray(data.sectors)
      || !Array.isArray(data.stocks)
      || !Array.isArray(data.ipos)
      || !Array.isArray(data.corporate_actions)
    ) {
      throw new Error("Market data file has an invalid format");
    }

    renderIndices(data.indices);
    renderSectorHeatmap(data.sectors);
    renderIpos(data.ipos);
    renderCorporateActions(data.corporate_actions);
    const sortedStocks = [...data.stocks].sort((a, b) => b.change_pct - a.change_pct);
    renderStockList(document.querySelector("#gainers-list"), sortedStocks.slice(0, 5));
    renderStockList(document.querySelector("#decliners-list"), sortedStocks.slice(-5).reverse());

    if (data.generated_at) {
      document.querySelector("#updated-at").textContent = dateFormat.format(new Date(data.generated_at));
      status.textContent = `Latest available data · ${data.source || "market data source"}`;
    } else {
      status.textContent = "The scheduled refresh has not published market data yet.";
    }
  } catch (error) {
    console.error("Could not load market data:", error);
    status.textContent = "Market data could not be loaded. Please try again later.";
  }
}

document.querySelector("#edition-date").textContent = new Intl.DateTimeFormat("en-IN", {
  dateStyle: "full",
  timeZone: "Asia/Kolkata",
}).format(new Date());

loadMarketData();
