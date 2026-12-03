// Skaičių, kainų ir datų formatavimas rodymui (bendra paieškos ir prekės puslapiams)

// 1.29 -> "1,29 €"   |   null -> "–"
function formatPrice(value) {
  if (value == null) return "–";
  return value.toFixed(2).replace(".", ",") + " €";
}

// 0.5, "l" -> "0,5 l"   |   500, "g" -> "500 g"
function formatQuantity(quantity, unit) {
  return `${String(quantity).replace(".", ",")} ${unit}`;
}

// Vieneto kainos vienetas pagal pakuotės vienetą
function unitPriceLabel(unit) {
  if (unit === "g" || unit === "kg") return "€/kg";
  if (unit === "ml" || unit === "l") return "€/l";
  return "€/vnt.";
}

// 1.155, "l" -> "1,16 €/l"
function formatUnitPrice(value, unit) {
  if (value == null) return "–";
  return value.toFixed(2).replace(".", ",") + " " + unitPriceLabel(unit);
}

// "2026-09-28T00:00:00" -> "2026-09-28"
function formatDate(iso) {
  return iso ? iso.slice(0, 10) : "";
}

// "lidl" -> "Lidl"
function chainName(code) {
  return code ? code.charAt(0).toUpperCase() + code.slice(1) : "";
}
