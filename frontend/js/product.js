// Atributų pavadinimai lietuviškai
const ATTRIBUTE_LABELS = {
  fat_pct: "Riebumas",
  type: "Rūšis",
  flavor: "Skonis",
  sliced: "Pjaustymas",
  aging: "Brandinimas",
  cocoa: "Kakava",
  egg_size: "Dydis",
  variety: "Veislė",
  color: "Spalva",
};

function attributeValue(key, value) {
  return key === "fat_pct" ? `${String(value).replace(".", ",")}%` : String(value);
}

// Kainos langelis: jei akcija – įprasta perbraukta, akcijos kaina paryškinta
function priceCell(offer) {
  if (offer.promo_price == null) return formatPrice(offer.price);
  return `<s>${formatPrice(offer.price)}</s> <strong>${formatPrice(offer.promo_price)}</strong>
          <span class="promo">akcija iki ${formatDate(offer.promo_until)}</span>`;
}

async function loadProduct() {
  const id = new URLSearchParams(location.search).get("id");
  if (!id) {
    showMessage("Nenurodyta prekė.", "error");
    return;
  }

  try {
    const p = await api("GET", `/api/products/${encodeURIComponent(id)}`);

    document.title = `${p.name} – Krepšelio palyginimas`;
    document.getElementById("name").textContent = p.name;

    // Prekės informacija
    const details = [
      ["Prekės ženklas", p.brand],
      ["Kategorija", p.category_name],
      ["Kiekis", formatQuantity(p.quantity, p.unit)],
      ["EAN", p.ean],
      ...Object.entries(p.attributes).map(([key, value]) =>
        [ATTRIBUTE_LABELS[key] || key, attributeValue(key, value)]),
    ];
    document.getElementById("details").innerHTML = details
      .filter(([, value]) => value)
      .map(([label, value]) => `<dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd>`)
      .join("");

    // Kainos tinkluose (backend'as grąžina pigiausią pirmą)
    const table = document.getElementById("offers");
    table.hidden = p.offers.length === 0;
    document.getElementById("empty").hidden = p.offers.length > 0;

    table.querySelector("tbody").innerHTML = p.offers.map((o, index) => {
      const cheapest = index === 0 && o.in_stock;
      return `
        <tr class="${cheapest ? "cheapest" : ""} ${o.in_stock ? "" : "out-of-stock"}">
          <td>${escapeHtml(o.chain_name)} ${cheapest ? '<span class="badge">Pigiausia</span>' : ""}</td>
          <td>${escapeHtml(o.name_in_chain)}</td>
          <td class="price">${priceCell(o)}</td>
          <td class="price">${formatPrice(o.card_price)}</td>
          <td class="price">${formatUnitPrice(o.unit_price, p.unit)}</td>
          <td>${o.in_stock ? "Taip" : "Nėra"}</td>
        </tr>`;
    }).join("");

    // 6.3: kainų istorija (atskira užklausa)
    loadHistory(id);
  } catch (e) {
    document.getElementById("name").textContent = "Prekė nerasta";
    showMessage(e.message, "error");
  }
}

// ---------- 6.3 Kainų istorija ----------

// Kiekvienas tinklas visada ta pačia spalva (spalva priklauso tinklui, ne jo vietai)
const CHAIN_COLORS = {
  rimi: "#257de0",
  maxima: "#f47230",
  lidl: "#00b894",
  iki: "#f2a600",
};

// "2026-09-08" -> "09-08"
function shortDate(iso) {
  return iso.slice(5);
}

async function loadHistory(id) {
  try {
    const history = await api("GET", `/api/products/${encodeURIComponent(id)}/history?days=90`);
    const box = document.getElementById("history");
    box.hidden = history.series.length === 0;
    document.getElementById("history-empty").hidden = history.series.length > 0;
    if (history.series.length === 0) return;

    drawHistoryChart(history);
    fillHistoryTable(history);
  } catch (e) {
    showMessage(e.message, "error");
  }
}

// Kiekvienam tinklui: kainos pagal datas (null, jei tą savaitę prekės nebuvo)
function pricesByDate(series, dates) {
  const byDate = Object.fromEntries(series.points.map(p => [p.date, p]));
  return dates.map(d => byDate[d] || null);
}

function drawHistoryChart(history) {
  new Chart(document.getElementById("history-chart"), {
    type: "line",
    data: {
      labels: history.dates.map(shortDate),
      datasets: history.series.map(s => {
        const color = CHAIN_COLORS[s.chain] || "#888888";
        const points = pricesByDate(s, history.dates);
        return {
          label: s.chain_name,
          data: points.map(p => (p ? p.price : null)),
          promo: points.map(p => (p ? p.promo_price != null : false)),
          borderColor: color,
          backgroundColor: color,
          borderWidth: 2,
          pointRadius: 4,           // 8 px skersmens taškai
          pointHoverRadius: 6,
          pointBorderColor: "#ffffff",
          pointBorderWidth: 2,      // baltas žiedas, kai taškai persidengia
          spanGaps: true,
        };
      }),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },   // užvedus – visi tinklai tą dieną
      plugins: {
        legend: {
          position: "top",
          align: "start",
          labels: { usePointStyle: true, boxWidth: 8, color: "#222" },
        },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const promo = ctx.dataset.promo[ctx.dataIndex] ? " (akcija)" : "";
              return ` ${ctx.dataset.label}: ${formatPrice(ctx.parsed.y)}${promo}`;
            },
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { color: "#666" },
        },
        y: {
          grid: { color: "#eef1f5" },
          border: { display: false },
          ticks: { color: "#666", callback: (value) => formatPrice(value) },
        },
      },
    },
  });
}

// Lentelė su tomis pačiomis kainomis (kad nereikėtų skaityti vien iš spalvų)
function fillHistoryTable(history) {
  const table = document.getElementById("history-table");
  table.querySelector("thead").innerHTML = `
    <tr><th>Tinklas</th>${history.dates.map(d => `<th>${shortDate(d)}</th>`).join("")}</tr>`;

  table.querySelector("tbody").innerHTML = history.series.map(s => {
    const color = CHAIN_COLORS[s.chain] || "#888888";
    const cells = pricesByDate(s, history.dates).map(p => {
      if (!p) return `<td class="price">–</td>`;
      const text = formatPrice(p.price);
      return `<td class="price">${p.promo_price != null ? `<strong>${text}</strong>` : text}</td>`;
    }).join("");
    return `
      <tr>
        <td><span class="swatch" style="background:${color}"></span>${escapeHtml(s.chain_name)}</td>
        ${cells}
      </tr>`;
  }).join("");
}

loadProduct();