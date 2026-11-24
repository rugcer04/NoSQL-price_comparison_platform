async function showHealth() {
  const box = document.getElementById("health");
  try {
    const health = await api("GET", "/api/health");
    box.innerHTML = Object.entries(health)
      .map(([db, status]) =>
        `<div class="db ${status === "ok" ? "ok" : "error"}">
           ${db}: ${status === "ok" ? "veikia" : status}
         </div>`)
      .join("");
  } catch (e) {
    box.innerHTML = `<div class="db error">${e.message}</div>`;
  }
}

showHealth();