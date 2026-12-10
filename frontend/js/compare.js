if (!localStorage.getItem("token")) {
  location.href = "login.html";
}

const USE_MOCK = false;

// 1.14 -> "1,14 €"
const money = new Intl.NumberFormat("lt-LT", { style: "currency", currency: "EUR" });

let chainCount = 4;   // kiek tinklų yra (pasirinkimui 1..N)
api("GET", "/api/chains")
  .then(chains => { chainCount = chains.length; })
  .catch(() => {});

// Sąrašo pasirinkimas 

async function loadListOptions() {
  const select = document.getElementById("list-select");
  try {
    const lists = await api("GET", "/api/lists");
    if (lists.length === 0) {
      select.innerHTML = `<option value="">Sąrašų nėra</option>`;
      return;
    }
    select.innerHTML = lists
      .map(l => `<option value="${l.id}">${escapeHtml(l.name)}</option>`)
      .join("");

    // Jei atėjom iš „Mano sąrašai“ su ?list=..., iškart palyginam
    const fromUrl = new URLSearchParams(location.search).get("list");
    if (fromUrl && lists.some(l => l.id === fromUrl)) {
      select.value = fromUrl;
      compare();
    }
  } catch (e) {
    showMessage(e.message, "error");
  }
}

document.getElementById("compare-btn").addEventListener("click", compare);

async function compare() {
  const listId = document.getElementById("list-select").value;
  if (!listId) return;

  const result = document.getElementById("result");
  result.innerHTML = `<p class="muted">Skaičiuojama...</p>`;
  try {
    const data = USE_MOCK ? mockComparison() : await api("GET", `/api/lists/${listId}/compare`);
    renderComparison(data);
    loadOptimal(listId);
  } catch (e) {
    result.innerHTML = "";
    showMessage(e.message, "error");
  }
}

// Rezultato atvaizdavimas

function renderComparison(data) {
  const result = document.getElementById("result");
  if (data.chains.length === 0) {
    result.innerHTML = `<p class="muted">Sąrašas tuščias, nėra ką lyginti.</p>`;
    return;
  }

  const cheapest = data.chains.find(c => c.chain_id === data.cheapest_chain_id);

  result.innerHTML = data.chains.map(chain => {
    const isCheapest = chain.chain_id === data.cheapest_chain_id;
    const difference = chain.total - cheapest.total;

    return `
      <details class="chain-card ${isCheapest ? "cheapest" : ""}">
        <summary>
          <span class="chain-name">${escapeHtml(chain.chain_name)}</span>
          ${isCheapest
            ? `<span class="badge best">Pigiausia</span>`
            : difference > 0 ? `<span class="muted">+${money.format(difference)}</span>` : ""}
          ${chain.missing.length
            ? `<span class="badge warn">Trūksta: ${chain.missing.length}</span>`
            : ""}
          <span class="chain-total">${money.format(chain.total)}</span>
        </summary>
        ${renderItems(chain)}
      </details>`;
  }).join("");
}

function renderItems(chain) {
  const rows = chain.items.map(item => {
    const badges = [
      item.is_promo ? `<span class="badge promo">Akcija</span>` : "",
      item.is_card_price ? `<span class="badge card-price">Su kortele</span>` : "",
      item.is_substitute ? `<span class="badge warn">Pakaitalas</span>` : "",
    ].join("");

    return `
      <tr>
        <td>
          ${escapeHtml(item.title)}
          ${item.is_substitute
            ? `<div class="substitute-note">Šios prekės nėra, pakeista į: <strong>${escapeHtml(item.product_name)}</strong></div>`
            : `<div class="muted">${escapeHtml(item.product_name)}</div>`}
        </td>
        <td>${item.qty} × ${money.format(item.price)} ${badges}</td>
        <td class="num">${money.format(item.line_total)}</td>
      </tr>`;
  }).join("");

  const missing = chain.missing.length
    ? `<p class="missing">Šiame tinkle nėra: ${chain.missing.map(m => escapeHtml(m.title)).join(", ")}</p>`
    : "";

  return `<table><tbody>${rows}</tbody></table>${missing}`;
}

// ---------- Optimalus krepšelis (6.2) ----------

async function loadOptimal(listId, maxChains) {
  const box = document.getElementById("optimal");
  box.innerHTML = `<p class="muted">Skaičiuojamas optimalus krepšelis...</p>`;
  try {
    const query = maxChains ? `?max_chains=${maxChains}` : "";   // be parametro: iš sąrašo nustatymų
    renderOptimal(listId, await api("GET", `/api/lists/${listId}/optimal${query}`));
  } catch (e) {
    box.innerHTML = "";
    showMessage(e.message, "error");
  }
}

function renderOptimal(listId, data) {
  const box = document.getElementById("optimal");
  if (data.stores.length === 0) {
    box.innerHTML = "";
    return;
  }

  const options = Array.from({ length: chainCount }, (_, i) => i + 1)
    .map(n => `<option value="${n}" ${n === data.max_chains ? "selected" : ""}>${n}</option>`)
    .join("");

  const stores = data.stores.map(store => `
    <div class="store">
      <h3>${escapeHtml(store.chain_name)} <span class="muted">${money.format(store.total)}</span></h3>
      <ul>
        ${store.items.map(i => `
          <li>
            ${escapeHtml(i.product_name)} × ${i.qty}
            <span class="muted">${money.format(i.line_total)}</span>
          </li>`).join("")}
      </ul>
    </div>`).join("");

  const missing = data.missing.length
    ? `<p class="missing">Niekur nėra: ${data.missing.map(m => escapeHtml(m.title)).join(", ")}</p>`
    : "";

  box.innerHTML = `
    <section class="card optimal">
      <div class="details-header">
        <h2>Optimalus krepšelis</h2>
        <label class="inline-label">Daugiausia tinklų:
          <select id="optimal-chains">${options}</select>
        </label>
      </div>
      <p class="optimal-summary">${optimalSummary(data)}</p>
      <div class="stores">${stores}</div>
      ${missing}
      <p class="optimal-total">Iš viso: <strong>${money.format(data.total)}</strong></p>
    </section>`;

  document.getElementById("optimal-chains")
    .addEventListener("change", event => loadOptimal(listId, event.target.value));
}

// Sakinys kaip FR7: „Daugumą pirk Lidl, o kavą – Rimi. Sutaupysi 1,85 €.“
function optimalSummary(data) {
  if (data.stores.length === 1) {
    return `Viską pirk <strong>${escapeHtml(data.stores[0].chain_name)}</strong>: skaidyti į kelis tinklus neapsimoka.`;
  }

  const [main, ...others] = data.stores;   // pirmas: tinklas su didžiausia suma
  const rest = others
    .map(s => `${s.items.map(i => escapeHtml(i.title)).join(", ")} – <strong>${escapeHtml(s.chain_name)}</strong>`)
    .join("; ");
  const savings = data.savings > 0
    ? ` Sutaupysi <strong>${money.format(data.savings)}</strong>, palyginti su pigiausiu vienu tinklu.`
    : "";

  // Pasirinkta daugiau tinklų, nei apsimoka lankyti (pvz. 4, bet užtenka 2)
  const fewer = data.stores.length < data.max_chains
    ? ` Daugiau nei ${data.stores.length} tinklus lankyti neapsimoka.`
    : "";

  return `Daugumą pirk <strong>${escapeHtml(main.chain_name)}</strong>, o ${rest}.${savings}${fewer}`;
}

// Netikri duomenys 

function mockComparison() {
  const item = (title, product_name, qty, price, extra = {}) => ({
    item_id: title, title, product_name, qty, price,
    line_total: Math.round(qty * price * 100) / 100,
    is_promo: false, is_card_price: false, is_substitute: false, ...extra,
  });

  return {
    cheapest_chain_id: "lidl",
    chains: [
      { chain_id: "lidl", chain_name: "Lidl", total: 6.87, missing: [], items: [
        item("Pienas (fat_pct: 2.5)", "Dvaro Pienas, 2.5%, 1 l", 2, 1.14),
        item("Jacobs Krönung kava malta 500 g", "Jacobs Krönung Kava, Malta, 500 g", 1, 4.59, { is_promo: true }),
      ]},
      { chain_id: "rimi", chain_name: "Rimi", total: 7.42, missing: [], items: [
        item("Pienas (fat_pct: 2.5)", "DVARO pienas 2.5% 1 l", 2, 1.09, { is_card_price: true }),
        item("Jacobs Krönung kava malta 500 g", "JACOBS Krönung kava malta 500 g", 1, 5.24),
      ]},
      { chain_id: "maxima", chain_name: "Maxima", total: 7.65, missing: [], items: [
        item("Pienas (fat_pct: 2.5)", "Pienas Rokiškio naminis 2.5% 1 l", 2, 1.19, { is_substitute: true }),
        item("Jacobs Krönung kava malta 500 g", "Kava Jacobs Krönung malta 500 g", 1, 5.27),
      ]},
      { chain_id: "iki", chain_name: "Iki", total: 2.58, missing: [{ item_id: "x", title: "Jacobs Krönung kava malta 500 g" }], items: [
        item("Pienas (fat_pct: 2.5)", "dvaro pienas 2.5% 1 l", 2, 1.29),
      ]},
    ],
  };
}

loadListOptions();