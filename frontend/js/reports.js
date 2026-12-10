// 7.4 Kainų ataskaitų puslapis (tik administratoriui – tikrina backend'as)

const CHAINS = ["rimi", "maxima", "lidl", "iki"];
const CHAIN_NAMES = { rimi: "Rimi", maxima: "Maxima", lidl: "Lidl", iki: "Iki" };
const CHAIN_COLORS = { rimi: "#257de0", maxima: "#f47230", lidl: "#00b894", iki: "#f2a600" };

// 2.5 -> "2,5 %"   |   su ženklu: "+2,5 %"   |   null -> "–"
function formatPct(value, withSign = false) {
  if (value == null) return "–";
  const sign = withSign && value > 0 ? "+" : "";
  return `${sign}${value.toFixed(1).replace(".", ",")} %`;
}

// Tinklo pavadinimas su jo spalvos kvadratėliu
function chainLabel(chain, name) {
  const color = CHAIN_COLORS[chain] || "#888888";
  return `<span class="swatch" style="background:${color}"></span>${escapeHtml(name || CHAIN_NAMES[chain] || chain)}`;
}

// Užpildo lentelę. Langeliai jau paruošti HTML (tekstas išvalytas su escapeHtml)
function fillTable(id, headers, rows) {
  const table = document.getElementById(id);
  if (rows.length === 0) {
    table.innerHTML = `<tr><td class="muted">Duomenų nėra.</td></tr>`;
    return;
  }
  table.innerHTML = `
    <thead><tr>${headers.map(h => `<th>${h}</th>`).join("")}</tr></thead>
    <tbody>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody>`;
}

// ---------- 1. Kainų pokytis pagal kategoriją ----------
async function loadCategoryChange(period) {
  const data = await api("GET", `/api/reports/prices/category-change?period=${period}`);

  document.getElementById("change-dates").textContent = data.date_from
    ? `Vidutinė įprasta kaina: ${data.date_from} savaitė palyginta su ${data.date_to} savaite (akcijos neįskaičiuotos).`
    : "";

  fillTable("category-change",
    ["Kategorija", "Kaina pradžioje", "Kaina pabaigoje", "Pokytis"],
    data.categories.map(c => [
      escapeHtml(c.category_name),
      `<span class="price">${formatPrice(c.avg_before)}</span>`,
      `<span class="price">${formatPrice(c.avg_after)}</span>`,
      `<strong>${formatPct(c.change_pct, true)}</strong>`,
    ]));
}

// ---------- 2. Pigiausias tinklas pagal kategoriją ----------
async function loadCheapestChain(period) {
  const data = await api("GET", `/api/reports/prices/cheapest-chain?period=${period}`);

  fillTable("cheapest-chain",
    ["Kategorija", "Pigiausias tinklas", ...CHAINS.map(ch => chainLabel(ch))],
    data.categories.map(c => [
      escapeHtml(c.category_name),
      `${chainLabel(c.cheapest_chain, c.cheapest_chain_name)} <strong>${formatPct(c.share_pct)}</strong>`,
      ...CHAINS.map(ch => formatPct(c.shares[ch] ?? 0)),
    ]));
}

// ---------- 3. Akcijos pagal tinklą ----------
async function loadPromotions(period) {
  const category = document.getElementById("promo-category").value;
  const query = category ? `&category=${encodeURIComponent(category)}` : "";
  const data = await api("GET", `/api/reports/prices/promotions?period=${period}${query}`);

  fillTable("promotions",
    ["Tinklas", "Prekių su akcija", "Akcijų dalis", "Vidutinė nuolaida", "Didžiausia nuolaida"],
    data.chains.map(c => [
      chainLabel(c.chain, c.chain_name),
      c.promo_products,
      formatPct(c.promo_share_pct),
      formatPct(c.avg_discount_pct),
      formatPct(c.max_discount_pct),
    ]));
}

// ---------- Paleidimas ----------
function period() {
  return document.getElementById("period").value;
}

async function loadAll() {
  try {
    // Visos trys ataskaitos kraunamos vienu metu
    await Promise.all([
      loadCategoryChange(period()),
      loadCheapestChain(period()),
      loadPromotions(period()),
    ]);
  } catch (e) {
    showMessage(e.message, "error");   // pvz. „Tik administratoriui“
  }
}

async function loadCategories() {
  try {
    const categories = await api("GET", "/api/categories");
    document.getElementById("promo-category").innerHTML += categories
      .map(c => `<option value="${escapeHtml(c.code)}">${escapeHtml(c.name)}</option>`)
      .join("");
  } catch (e) {
    showMessage(e.message, "error");
  }
}

document.getElementById("period").addEventListener("change", loadAll);
document.getElementById("promo-category").addEventListener("change", () =>
  loadPromotions(period()).catch(e => showMessage(e.message, "error")));

loadCategories();
loadAll();
