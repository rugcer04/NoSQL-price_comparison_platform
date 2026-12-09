if (!localStorage.getItem("token")) {
  location.href = "login.html";
}

let lists = [];          // visi vartotojo sąrašai
let selectedId = null;   // kuris atidarytas
let chainCount = 4;      // kiek tinklų yra (max_chains pasirinkimui)
let categories = [];     // kategorijos bendros prekės formai

// Atributų pavadinimai lietuviškai
const ATTRIBUTE_LABELS = {
  fat_pct: "Riebumas, %",
  flavor: "Skonis",
  type: "Rūšis",
  sliced: "Pjaustymas",
  aging: "Brandinimas",
  egg_size: "Dydis",
  cocoa: "Kakava",
  variety: "Veislė",
  color: "Spalva",
};

// Kairė pusė: sąrašai 

async function loadLists() {
  try {
    lists = await api("GET", "/api/lists");
    renderLists();
  } catch (e) {
    showMessage(e.message, "error");
  }
}

function renderLists() {
  const ul = document.getElementById("lists");
  if (lists.length === 0) {
    ul.innerHTML = `<li class="muted">Sąrašų dar nėra.</li>`;
    return;
  }
  ul.innerHTML = lists.map(l => `
    <li class="${l.id === selectedId ? "selected" : ""}">
      <button class="star ${l.is_favorite ? "on" : ""}" title="Mėgstamas"
              onclick="toggleFavorite('${l.id}', ${!l.is_favorite})">★</button>
      <a href="#" onclick="selectList('${l.id}'); return false;">${escapeHtml(l.name)}</a>
      <span class="muted">${l.item_count}</span>
    </li>`).join("");
}

document.getElementById("create-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  try {
    const created = await api("POST", "/api/lists", { name: form.name.value });
    form.reset();
    selectedId = created.id;
    await loadLists();
    loadList(created.id);
  } catch (e) {
    showMessage(e.message, "error");
  }
});

async function toggleFavorite(id, value) {
  try {
    await api("PUT", `/api/lists/${id}`, { is_favorite: value });
    loadLists();
  } catch (e) {
    showMessage(e.message, "error");
  }
}

function selectList(id) {
  selectedId = id;
  renderLists();
  loadList(id);
}

// Dešinė pusė: pasirinktas sąrašas 

async function loadList(id) {
  try {
    renderDetails(await api("GET", `/api/lists/${id}`));
  } catch (e) {
    showMessage(e.message, "error");
  }
}

function renderDetails(list) {
  const options = Array.from({ length: chainCount }, (_, i) => i + 1)
    .map(n => `<option value="${n}" ${n === list.max_chains ? "selected" : ""}>${n}</option>`)
    .join("");

  const rows = list.items.map(item => `
    <tr>
      <td>${escapeHtml(item.title)}</td>
      <td class="muted">${item.type === "specific" ? "Konkreti" : "Bendra"}</td>
      <td><input class="qty" type="number" min="1" max="99" value="${item.qty}"
                 onchange="changeQty('${item.item_id}', this.value)"></td>
      <td><button class="btn reject" onclick="removeItem('${item.item_id}')">Išimti</button></td>
    </tr>`).join("");

  document.getElementById("details").innerHTML = `
    <div class="details-header">
      <h2>${escapeHtml(list.name)}</h2>
      <div>
        <a class="btn primary" href="compare.html?list=${list.id}">Palyginti</a>
        <button class="btn reject" onclick="deleteList('${list.id}')">Ištrinti sąrašą</button>
      </div>
    </div>
    <p id="inflation" class="muted"></p>
    <label class="inline-label">Kiek tinklų sutinku aplankyti:
      <select onchange="changeMaxChains(this.value)">${options}</select>
    </label>
        ${list.items.length === 0
      ? `<p class="muted">Sąrašas tuščias.</p>`
      : `<table>
           <thead><tr><th>Prekė</th><th>Tipas</th><th>Kiekis</th><th></th></tr></thead>
           <tbody>${rows}</tbody>
         </table>`}

    <div class="add-sections">
      <div>
        <h3>Pridėti konkrečią prekę</h3>
        <form id="search-form" class="inline-form">
          <input name="q" placeholder="Pvz. dvaro pienas" required>
          <button class="btn primary" type="submit">Ieškoti</button>
        </form>
        <ul id="search-results" class="result-list"></ul>
      </div>

      <div>
        <h3>Pridėti bendrą prekę</h3>
        <form id="generic-form">
          <label>Kategorija
            <select name="category" required>
              <option value="">Pasirinkite...</option>
              ${categories.map(c =>
                `<option value="${escapeHtml(c.code)}">${escapeHtml(c.name)}</option>`).join("")}
            </select>
          </label>
          <div id="generic-kind"></div>
          <div id="generic-filters"></div>
          <button class="btn primary" type="submit">Pridėti</button>
        </form>
      </div>
    </div>
  `;

  bindAddForms();
  if (list.items.length) loadInflation(list.id);
}

// Asmeninė infliacija: kiek sąrašas pabrango per 3 mėn. (7.2)
async function loadInflation(listId) {
  const box = document.getElementById("inflation");
  try {
    const data = await api("GET", `/api/lists/${listId}/inflation`);
    if (data.change_pct === null) return;
    const word = data.change_pct >= 0 ? "pabrango" : "atpigo";
    const sign = data.change_pct > 0 ? "+" : "";
    box.innerHTML = `Asmeninė infliacija: nuo ${data.from} iki ${data.to} šis sąrašas ${word} `
      + `<strong>${sign}${data.change_pct}%</strong> (${data.old_total} € → ${data.new_total} €).`;
  } catch (e) {
    box.textContent = "";   // jei nepavyko, tiesiog nerodom
  }
}

//  Prekių pridėjimas 

function bindAddForms() {
  document.getElementById("search-form").addEventListener("submit", searchProducts);
  const genericForm = document.getElementById("generic-form");
  genericForm.category.addEventListener("change", () => loadKinds(genericForm.category.value));
  genericForm.addEventListener("submit", addGeneric);
}

async function searchProducts(event) {
  event.preventDefault();
  const ul = document.getElementById("search-results");
  const q = encodeURIComponent(event.target.q.value);
  try {
    const data = await api("GET", `/api/products/search?q=${q}&limit=10`);
    if (data.results.length === 0) {
      ul.innerHTML = `<li class="muted">Nieko nerasta.</li>`;
      return;
    }
    ul.innerHTML = data.results.map(p => `
      <li>
        <span>${escapeHtml(p.name)}</span>
        <button class="btn approve" onclick="addSpecific('${p.product_id}')">Pridėti</button>
      </li>`).join("");
  } catch (e) {
    showMessage(e.message, "error");
  }
}

async function addSpecific(productId) {
  await addItem({ type: "specific", product_id: productId, qty: 1 });
}

// "bulvės" -> "Bulvės"
function capitalize(text) {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

// 1 žingsnis: pasirinkus kategoriją – kokios prekės joje yra (bulvės, morkos...)
async function loadKinds(categoryId) {
  const kindBox = document.getElementById("generic-kind");
  document.getElementById("generic-filters").innerHTML = "";   // seni filtrai nebetinka
  if (!categoryId) {
    kindBox.innerHTML = "";
    return;
  }
  try {
    const options = await api("GET", `/api/lists/filter-options/${categoryId}`);

    kindBox.innerHTML = `
      <label>Prekė
        <select name="kind" required>
          <option value="">Pasirinkite...</option>
          ${options.kinds.map(k =>
            `<option value="${escapeHtml(k)}">${escapeHtml(capitalize(k))}</option>`).join("")}
        </select>
      </label>`;

    const kindSelect = document.getElementById("generic-form").kind;
    kindSelect.addEventListener("change", () => loadFilters(categoryId, kindSelect.value));

    // Jei kategorijoje tik viena prekė (pvz. „Pienas“) – parenkam ją iš karto
    if (options.kinds.length === 1) {
      kindSelect.value = options.kinds[0];
      loadFilters(categoryId, kindSelect.value);
    }
  } catch (e) {
    showMessage(e.message, "error");
  }
}

// 2 žingsnis: pasirinktos prekės savybės ir dydžiai
async function loadFilters(categoryId, kind) {
  const box = document.getElementById("generic-filters");
  if (!kind) {
    box.innerHTML = "";
    return;
  }
  try {
    const options = await api("GET",
      `/api/lists/filter-options/${categoryId}?kind=${encodeURIComponent(kind)}`);

    const attributeSelects = Object.entries(options.attributes).map(([key, values]) => `
      <label>${escapeHtml(ATTRIBUTE_LABELS[key] || key)}
        <select name="attr:${escapeHtml(key)}">
          <option value="">Bet koks</option>
          ${values.map(v => `<option value="${escapeHtml(String(v))}">${escapeHtml(String(v))}</option>`).join("")}
        </select>
      </label>`).join("");

    const sizeSelect = `
      <label>Dydis
        <select name="size">
          <option value="">Bet koks</option>
          ${options.sizes.map(s =>
            `<option value="${s.quantity}|${escapeHtml(s.unit)}">${s.quantity} ${escapeHtml(s.unit)}</option>`).join("")}
        </select>
      </label>`;

    box.innerHTML = attributeSelects + sizeSelect;
  } catch (e) {
    showMessage(e.message, "error");
  }
}

async function addGeneric(event) {
  event.preventDefault();
  const form = event.target;
  const filters = { kind: form.kind.value };   // prekė privaloma, pvz. "bulvės"

  for (const select of form.querySelectorAll("#generic-filters select")) {
    if (!select.value) continue;   // „Bet koks“: filtro nededam
    if (select.name === "size") {
      const [quantity, unit] = select.value.split("|");
      filters.quantity = Number(quantity);
      filters.unit = unit;
    } else {
      const key = select.name.replace("attr:", "");
      const number = Number(select.value);
      filters[key] = isNaN(number) ? select.value : number;   // "2.5" -> 2.5, "malta" lieka tekstu
    }
  }

  await addItem({ type: "generic", category_id: form.category.value, filters, qty: 1 });
}

async function addItem(item) {
  try {
    renderDetails(await api("POST", `/api/lists/${selectedId}/items`, item));
    loadLists();
    showMessage("Prekė pridėta.", "success");
  } catch (e) {
    showMessage(e.message, "error");
  }
}

async function changeMaxChains(value) {
  try {
    await api("PUT", `/api/lists/${selectedId}`, { max_chains: Number(value) });
    showMessage("Išsaugota.", "success");
  } catch (e) {
    showMessage(e.message, "error");
  }
}

async function changeQty(itemId, qty) {
  try {
    renderDetails(await api("PUT", `/api/lists/${selectedId}/items/${itemId}`, { qty: Number(qty) }));
  } catch (e) {
    showMessage(e.message, "error");
  }
}

async function removeItem(itemId) {
  try {
    renderDetails(await api("DELETE", `/api/lists/${selectedId}/items/${itemId}`));
    loadLists();   // atnaujinam prekių skaičių kairėje
  } catch (e) {
    showMessage(e.message, "error");
  }
}

async function deleteList(id) {
  if (!confirm("Ar tikrai ištrinti šį sąrašą?")) return;
  try {
    await api("DELETE", `/api/lists/${id}`);
    selectedId = null;
    document.getElementById("details").innerHTML = `<p class="muted">Pasirinkite sąrašą kairėje.</p>`;
    loadLists();
  } catch (e) {
    showMessage(e.message, "error");
  }
}

// Paleidimas 

api("GET", "/api/chains")
  .then(chains => { chainCount = chains.length; })
  .catch(() => {});
loadLists();

api("GET", "/api/categories")
  .then(data => { categories = data; })
  .catch(() => {});
