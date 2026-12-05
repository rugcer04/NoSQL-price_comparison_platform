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
  } catch (e) {
    document.getElementById("name").textContent = "Prekė nerasta";
    showMessage(e.message, "error");
  }
}

loadProduct();
