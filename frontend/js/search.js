const form = document.getElementById("search-form");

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
  const tbody = table.querySelector("tbody");

  try {
    params.set("limit", "50");
    const data = await api("GET", `/api/products/search?${params}`);

    table.hidden = data.results.length === 0;
    if (data.results.length === 0) {
      info.textContent = "Nieko nerasta.";
    } else if (data.fuzzy_used) {
      info.textContent = `Tikslių atitikmenų nėra. Rodomi panašūs rezultatai (${data.total}).`;
    } else {
      info.textContent = `Rasta prekių: ${data.total}.`;
    }

    tbody.innerHTML = data.results.map(p => `
      <tr>
        <td><a href="product.html?id=${encodeURIComponent(p.product_id)}">${escapeHtml(p.name)}</a></td>
        <td>${escapeHtml(p.brand)}</td>
        <td>${formatQuantity(p.quantity, p.unit)}</td>
        <td class="price">${p.cheapest ? formatPrice(p.cheapest.price) : "–"}</td>
        <td>${p.cheapest ? escapeHtml(chainName(p.cheapest.chain)) : "nėra prekyboje"}</td>
        <td>${p.chains_count}</td>
      </tr>`).join("");
  } catch (e) {
    table.hidden = true;
    showMessage(e.message, "error");
  }
}

// ---------- Įvykiai ----------

form.addEventListener("submit", (event) => {
  event.preventDefault();   // neleidžiam naršyklei perkrauti puslapio
  search();
});

form.category.addEventListener("change", async () => {
  await loadBrands();
  search();
});

form.brand.addEventListener("change", search);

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
