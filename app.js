const numberFormat = new Intl.NumberFormat("en-IN", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const dateFormat = new Intl.DateTimeFormat("en-IN", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "Asia/Kolkata",
});

function formatPrice(value) {
  return numberFormat.format(value);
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

function renderSectorHeatmap(stocks) {
  const grid = document.querySelector("#sectors-grid");
  const sectorGroups = new Map();

  stocks.forEach((stock) => {
    if (!stock.sector || typeof stock.change_pct !== "number") return;
    const group = sectorGroups.get(stock.sector) || [];
    group.push(stock);
    sectorGroups.set(stock.sector, group);
  });

  if (!sectorGroups.size) {
    setEmptyState(grid, "Sector readings are not available in the latest update.");
    return;
  }

  const sectors = [...sectorGroups.entries()].map(([name, members]) => ({
    name,
    members,
    changePct: members.reduce((total, stock) => total + stock.change_pct, 0) / members.length,
  })).sort((a, b) => b.changePct - a.changePct);

  const cards = sectors.map((sector) => {
    const card = document.createElement("article");
    const direction = sector.changePct >= 0 ? "positive" : "negative";
    const sign = sector.changePct > 0 ? "+" : "";
    card.className = `sector-tile ${direction} heat-${getHeatLevel(sector.changePct)}`;

    const heading = document.createElement("div");
    heading.className = "sector-heading";
    const name = document.createElement("h3");
    name.textContent = sector.name;
    const change = document.createElement("strong");
    change.className = "sector-change";
    change.textContent = `${sign}${sector.changePct.toFixed(2)}%`;
    heading.append(name, change);

    const count = document.createElement("p");
    count.className = "sector-count";
    count.textContent = `${sector.members.length} tracked ${sector.members.length === 1 ? "company" : "companies"}`;

    const members = document.createElement("ul");
    members.className = "sector-members";
    sector.members.forEach((stock) => {
      const item = document.createElement("li");
      const symbol = document.createElement("span");
      symbol.textContent = stock.symbol.replace(/\.NS$/, "");
      const memberChange = document.createElement("span");
      const memberSign = stock.change_pct > 0 ? "+" : "";
      memberChange.textContent = `${memberSign}${stock.change_pct.toFixed(2)}%`;
      item.append(symbol, memberChange);
      members.append(item);
    });

    card.append(heading, count, members);
    return card;
  });

  grid.replaceChildren(...cards);
}

async function loadMarketData() {
  const status = document.querySelector("#data-status");
  try {
    const response = await fetch("data/market.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`Market data request failed with status ${response.status}`);
    }

    const data = await response.json();
    if (!Array.isArray(data.indices) || !Array.isArray(data.stocks)) {
      throw new Error("Market data file has an invalid format");
    }

    renderIndices(data.indices);
    renderSectorHeatmap(data.stocks);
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
