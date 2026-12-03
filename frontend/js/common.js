// Apsauga: tekstas iš duomenų bazės rodomas kaip tekstas, ne kaip HTML
function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

// Pranešimas elemente <p id="message">, dingsta po 3 sekundžių
let messageTimer;

function showMessage(text, type) {
  const message = document.getElementById("message");
  message.textContent = text;
  message.className = `message ${type}`;
  message.hidden = false;

  clearTimeout(messageTimer);
  messageTimer = setTimeout(() => { message.hidden = true; }, 3000);
}