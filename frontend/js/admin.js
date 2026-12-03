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