async function loadSuggestions() {
  const table = document.getElementById("suggestions");
  const tbody = table.querySelector("tbody");
  const empty = document.getElementById("empty");

  try {
    const items = await api("GET", "/api/admin/match-suggestions");

    // Nėra pasiūlymų: slepiam lentelę, rodom tekstą
    table.hidden = items.length === 0;
    empty.hidden = items.length > 0;

    tbody.innerHTML = items.map(s => `
      <tr>
        <td>${escapeHtml(s.chain)}</td>
        <td>${escapeHtml(s.chain_product_name)}</td>
        <td>${escapeHtml(s.suggested_product_name)}</td>
        <td>${Math.round(s.score * 100)}%</td>
        <td class="actions">
          <button class="btn approve" onclick="resolve('${s.id}', 'approve')">Patvirtinti</button>
          <button class="btn reject" onclick="resolve('${s.id}', 'reject')">Atmesti</button>
        </td>
      </tr>`).join("");
  } catch (e) {
    table.hidden = true;
    empty.hidden = true;
    showMessage(e.message, "error");
  }
}

async function resolve(id, action) {
  try {
    await api("POST", `/api/admin/match-suggestions/${id}/${action}`);
    showMessage(
      action === "approve" ? "Susiejimas patvirtintas." : "Atmesta, sukurta nauja prekė.",
      "success"
    );
  } catch (e) {
    showMessage(e.message, "error");
  }
  loadSuggestions();   // atnaujinam lentelę
}

loadSuggestions();

// ---------- Vartotojų ataskaitos (7.2) ----------

const money = new Intl.NumberFormat("lt-LT", { style: "currency", currency: "EUR" });

// Užpildo lentelę: antraštės + eilutės
function fillTable(id, headers, rows) {
  const table = document.getElementById(id);
  if (rows.length === 0) {
    table.innerHTML = `<tr><td class="muted">Duomenų nėra.</td></tr>`;
    return;
  }
  table.innerHTML = `
    <thead><tr>${headers.map(h => `<th>${h}</th>`).join("")}</tr></thead>
    <tbody>${rows.map(r => `<tr>${r.map(c => `<td>${escapeHtml(String(c))}</td>`).join("")}</tr>`).join("")}</tbody>`;
}

async function loadUserReports() {
  const days = document.getElementById("report-days").value;
  try {
    const [searches, savings] = await Promise.all([
      api("GET", `/api/reports/searches?days=${days}`),
      api("GET", `/api/reports/savings?period=week&days=${days}`),
    ]);

    fillTable("top-searches", ["Paieška", "Kartų"],
      searches.top.map(s => [s.query, s.count]));
    fillTable("not-found", ["Paieška", "Kartų"],
      searches.not_found.map(s => [s.query, s.count]));
    fillTable("savings", ["Savaitė nuo", "Palyginimų", "Vartotojų", "Sutaupyta"],
      savings.rows.map(r => [r.period, r.comparisons, r.users, money.format(r.total_savings)]));

    document.getElementById("savings-total").innerHTML =
      `Iš viso per ${days} d.: <strong>${money.format(savings.total_savings)}</strong>`;
  } catch (e) {
    showMessage(e.message, "error");
  }
}

document.getElementById("report-days").addEventListener("change", loadUserReports);
loadUserReports();

// ---------- Sistemos būsena ----------

async function showHealth() {
  const box = document.getElementById("health");
  try {
    const health = await api("GET", "/api/health");
    box.innerHTML = Object.entries(health)
      .map(([db, status]) =>
        `<div class="db ${status === "ok" ? "ok" : "error"}">
           ${escapeHtml(db)}: ${status === "ok" ? "veikia" : escapeHtml(status)}
         </div>`)
      .join("");
  } catch (e) {
    box.innerHTML = `<div class="db error">${escapeHtml(e.message)}</div>`;
  }
}

showHealth();