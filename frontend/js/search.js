const form = document.getElementById("search-form");

let lastResults = [];   // paskutinės paieškos rezultatai (rikiuojami be naujos užklausos)
let myLists = null;     // vartotojo sąrašai „Į sąrašą“ meniu (užkraunami pirmą kartą)

// ---------- Filtrų sąrašai ----------

async function loadCategories() {
  const categories = await api("GET", "/api/categories");
  form.category.innerHTML =
    `<option value="">Visos kategorijos</option>` +
    categories.map(c =>
      `<option value="${escapeHtml(c.code)}">${escapeHtml(c.name)}</option>`).join("");
}

// Prekės ženklai priklauso nuo pasirinktos kategorijos
async function loadBrands() {
  const category = form.category.value;
  const path = category
    ? `/api/brands?category=${encodeURIComponent(category)}`
    : "/api/brands";
  const brands = await api("GET", path);

  const selected = form.brand.value;   // išsaugom pasirinkimą, jei jis dar tinka
  form.brand.innerHTML =
    `<option value="">Visi prekės ženklai</option>` +
    brands.map(b => `<option value="${escapeHtml(b)}">${escapeHtml(b)}</option>`).join("");
  if (brands.includes(selected)) form.brand.value = selected;
}

// ---------- Paieška ----------

async function search() {
  // Užpildyti laukai -> ?q=...&category=...&brand=...
  const params = new URLSearchParams();
  for (const name of ["q", "category", "brand"]) {
    const value = form[name].value.trim();
    if (value) params.set(name, value);
  }

  // Paieška įrašoma į adresą, kad grįžus iš prekės puslapio ji išliktų
  history.replaceState(null, "", params.toString() ? `?${params}` : location.pathname);

  const info = document.getElementById("info");
  const table = document.getElementById("results");

  try {
    params.set("limit", "50");
    const data = await api("GET", `/api/products/search?${params}`);

    table.hidden = data.results.length === 0;
    if (data.results.length === 0) {
      info.innerHTML = "Nieko nerasta." + emptyHints();
    } else if (data.fuzzy_used) {
      info.textContent = `Tikslių atitikmenų nėra. Rodomi panašūs rezultatai (${data.total}).`;
    } else {
      info.textContent = `Rasta prekių: ${data.total}.`;
    }

    lastResults = data.results;
    document.getElementById("sort-label").hidden = data.results.length === 0;
    renderResults();
  } catch (e) {
    table.hidden = true;
    showMessage(e.message, "error");
  }
}

// ---------- Kai nieko nerasta: greiti pasiūlymai ----------

// Pvz. „pienas“ + kategorija „Kiaušiniai“ -> pasiūlom nuimti kategoriją arba tekstą
function emptyHints() {
  const q = form.q.value.trim();
  const hasFilters = form.category.value || form.brand.value;
  if (!q || !hasFilters) return "";

  const hints = [
    `<button type="button" class="link-btn" data-action="drop-filters">` +
      `Ieškoti „${escapeHtml(q)}“ visose kategorijose</button>`,
  ];
  if (form.category.value) {
    const categoryName = form.category.options[form.category.selectedIndex].text;
    hints.push(`<button type="button" class="link-btn" data-action="drop-text">` +
      `Rodyti visas kategorijos „${escapeHtml(categoryName)}“ prekes</button>`);
  }
  return `<span class="hints">${hints.join("")}</span>`;
}

document.getElementById("info").addEventListener("click", async (event) => {
  const button = event.target.closest(".link-btn");
  if (!button) return;

  if (button.dataset.action === "drop-filters") {
    // Paliekam tekstą, nuimam kategoriją ir prekės ženklą
    form.category.value = "";
    await loadBrands();
    form.brand.value = "";
  } else if (button.dataset.action === "drop-text") {
    // Paliekam kategoriją, ištrinam tekstą
    form.q.value = "";
  }
  search();
});

// ---------- Rikiavimas ir lentelė ----------

function sortedResults() {
  const sort = document.getElementById("sort").value;
  const rows = [...lastResults];
  if (sort === "relevance") return rows;   // tokia tvarka, kokią grąžino Elasticsearch

  const direction = sort === "price-asc" ? 1 : -1;
  return rows.sort((a, b) => {
    const pa = a.cheapest ? a.cheapest.price : null;
    const pb = b.cheapest ? b.cheapest.price : null;
    if (pa == null && pb == null) return 0;
    if (pa == null) return 1;    // prekės be kainos – visada gale
    if (pb == null) return -1;
    return (pa - pb) * direction;
  });
}

function renderResults() {
  const tbody = document.querySelector("#results tbody");
  tbody.innerHTML = sortedResults().map(p => `
    <tr>
      <td><a href="product.html?id=${encodeURIComponent(p.product_id)}">${escapeHtml(p.name)}</a></td>
      <td>${escapeHtml(p.brand)}</td>
      <td>${formatQuantity(p.quantity, p.unit)}</td>
      <td class="price">${p.cheapest ? formatPrice(p.cheapest.price) : "–"}</td>
      <td>${p.cheapest ? escapeHtml(chainName(p.cheapest.chain)) : "nėra prekyboje"}</td>
      <td>${p.chains_count}</td>
      <td><button class="btn small add-to-list" data-id="${escapeHtml(p.product_id)}">Į sąrašą</button></td>
    </tr>`).join("");
}

// ---------- „Į sąrašą“ meniu ----------

const menu = document.createElement("div");
menu.className = "list-menu-popup";
menu.hidden = true;
document.body.appendChild(menu);
let menuButton = null;   // mygtukas, prie kurio atidarytas meniu

async function openListMenu(button) {
  if (!localStorage.getItem("token")) {
    showMessage("Norėdami pridėti prekę į sąrašą, prisijunkite.", "error");
    return;
  }
  try {
    if (!myLists) myLists = await api("GET", "/api/lists");
  } catch (e) {
    showMessage(e.message, "error");
    return;
  }

  menuButton = button;
  menu.dataset.product = button.dataset.id;
  menu.innerHTML = `
    <div class="menu-title">Pridėti į sąrašą</div>
    ${myLists.length === 0 ? `<p class="menu-empty">Sąrašų dar nėra.</p>` : ""}
    ${myLists.map(l => `
      <button class="menu-item" data-list="${escapeHtml(l.id)}">
        ${l.is_favorite ? "★ " : ""}${escapeHtml(l.name)}
        <span class="muted">${l.item_count}</span>
      </button>`).join("")}
    <form class="menu-new">
      <input name="list_name" placeholder="Naujas sąrašas" required>
      <button class="btn primary" type="submit">Sukurti</button>
    </form>`;

  // Meniu po mygtuku, lygiuojamas pagal jo dešinį kraštą
  const rect = button.getBoundingClientRect();
  menu.style.top = `${rect.bottom + window.scrollY + 4}px`;
  menu.style.left = `${Math.max(8, rect.right + window.scrollX - 280)}px`;
  menu.hidden = false;
}

async function addToList(listId) {
  const list = myLists.find(l => l.id === listId);
  const button = menuButton;
  menu.hidden = true;
  try {
    await api("POST", `/api/lists/${listId}/items`,
              { type: "specific", product_id: menu.dataset.product, qty: 1 });
    if (list) list.item_count += 1;
    showMessage(`Pridėta į „${list ? list.name : "sąrašą"}“.`, "success");

    // Trumpas patvirtinimas ant paties mygtuko (pranešimas viršuje gali būti nematomas)
    if (button) {
      button.textContent = "Pridėta";
      button.disabled = true;
      setTimeout(() => { button.textContent = "Į sąrašą"; button.disabled = false; }, 1500);
    }
  } catch (e) {
    showMessage(e.message, "error");
  }
}

// Paspaudimai lentelėje: „Į sąrašą“
document.querySelector("#results tbody").addEventListener("click", (event) => {
  const button = event.target.closest(".add-to-list");
  if (!button) return;
  if (!menu.hidden && menuButton === button) {
    menu.hidden = true;   // antras paspaudimas uždaro meniu
    return;
  }
  openListMenu(button);
});

// Paspaudimai meniu: esamas sąrašas
menu.addEventListener("click", (event) => {
  const item = event.target.closest(".menu-item");
  if (item) addToList(item.dataset.list);
});

// Naujas sąrašas: sukuriam ir iškart pridedam prekę
menu.addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = event.target.elements.list_name.value.trim();
  if (!name) return;
  try {
    const created = await api("POST", "/api/lists", { name });
    myLists.unshift(created);
    await addToList(created.id);
  } catch (e) {
    showMessage(e.message, "error");
  }
});

// Uždarymas: paspaudus kitur arba Escape
document.addEventListener("click", (event) => {
  if (!menu.hidden && !menu.contains(event.target) && !event.target.closest(".add-to-list")) {
    menu.hidden = true;
  }
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") menu.hidden = true;
});

// ---------- Įvykiai ----------

form.addEventListener("submit", (event) => {
  event.preventDefault();   // neleidžiam naršyklei perkrauti puslapio
  search();
});

// Pasirinkus kategoriją – naršom visą kategoriją, todėl senas paieškos tekstas
// (pvz. „pienas“, kai renkamės „Arbata“) išvalomas
form.category.addEventListener("change", async () => {
  form.q.value = "";
  await loadBrands();
  search();
});

form.brand.addEventListener("change", search);

document.getElementById("sort").addEventListener("change", renderResults);

// ---------- Puslapio atidarymas ----------

async function init() {
  // Jei adrese jau yra paieška (pvz., grįžus atgal) – atkuriam ją
  const params = new URLSearchParams(location.search);

  try {
    await loadCategories();
    form.q.value = params.get("q") || "";
    form.category.value = params.get("category") || "";
    await loadBrands();
    form.brand.value = params.get("brand") || "";
  } catch (e) {
    showMessage(e.message, "error");
  }

  if ([...params.keys()].length > 0) search();
}

init();