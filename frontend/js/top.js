// Pagrindinis puslapis: šios savaitės akcijos ir populiariausios prekės

// Nuoroda į prekės puslapį
function productLink(id, name) {
  return `<a href="product.html?id=${encodeURIComponent(id)}">${escapeHtml(name)}</a>`;
}

// ---------- Šios savaitės akcijos (kortelės) ----------
async function loadTopDeals() {
  const box = document.getElementById("top-deals");
  try {
    const deals = await api("GET", "/api/top/deals?limit=8");
    if (deals.length === 0) {
      box.textContent = "Akcijų šiuo metu nėra.";
      return;
    }

    box.innerHTML = deals.map(d => `
      <div class="card deal-card">
        <span class="discount">−${Math.round(d.discount_pct)} %</span>
        ${productLink(d.product_id, d.name)}
        <span class="note">${escapeHtml(d.chain_name)} · akcija iki ${formatDate(d.promo_until)}</span>
        <div class="deal-prices">
          <s>${formatPrice(d.price)}</s>
          <strong>${formatPrice(d.promo_price)}</strong>
        </div>
      </div>`).join("");
  } catch (e) {
    box.textContent = `Nepavyko įkelti akcijų: ${e.message}`;
  }
}

// ---------- Populiariausios prekės (lentelė) ----------
async function loadTopProducts() {
  const box = document.getElementById("top-products");
  try {
    const products = await api("GET", "/api/top/products?limit=8");
    if (products.length === 0) {
      box.textContent = "Dar nėra peržiūrų. Atidarykite kelias prekes paieškoje – jos atsiras čia.";
      return;
    }

    box.innerHTML = `
      <table>
        <thead>
          <tr><th>Prekė</th><th>Peržiūros</th><th>Pigiausia kaina</th><th>Kur pigiausia</th></tr>
        </thead>
        <tbody>
          ${products.map(p => `
            <tr>
              <td>${productLink(p.product_id, p.name)}</td>
              <td>${p.views}</td>
              <td class="price">${p.cheapest ? formatPrice(p.cheapest.price) : "–"}</td>
              <td>${p.cheapest ? escapeHtml(p.cheapest.chain_name) : "–"}</td>
            </tr>`).join("")}
        </tbody>
      </table>`;
  } catch (e) {
    box.textContent = `Nepavyko įkelti populiariausių prekių: ${e.message}`;
  }
}

loadTopDeals();
loadTopProducts();