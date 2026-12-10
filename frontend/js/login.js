// Formos laukus paverčia objektu: { email: "...", password: "..." }
function formData(form) {
  return Object.fromEntries(new FormData(form));
}

async function login(email, password) {
  const result = await api("POST", "/api/auth/login", { email, password });
  localStorage.setItem("token", result.token);
  localStorage.setItem("user", JSON.stringify(result.user));
  return result.user;
}

async function loginAndRedirect(email, password) {
  await login(email, password);
  location.href = "index.html";
}

document.getElementById("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();   // neleidžiam naršyklei perkrauti puslapio
  const data = formData(event.target);
  try {
    await loginAndRedirect(data.email, data.password);
  } catch (e) {
    showMessage(e.message, "error");
  }
});

document.getElementById("register-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = formData(event.target);
  try {
    await api("POST", "/api/auth/register", data);
    const user = await login(data.email, data.password);   // iškart prijungiam
    await askLoyaltyCards(user);                            // naujam vartotojui – kortelių klausimas
  } catch (e) {
    showMessage(e.message, "error");
  }
});

// ---------- Po registracijos: lojalumo kortelių langelis ----------

const cardsDialog = document.getElementById("cards-dialog");
const cardsForm = document.getElementById("cards-form");
let newUser = null;   // ką tik užsiregistravęs vartotojas

function goHome() {
  location.href = "index.html";
}

async function askLoyaltyCards(user) {
  newUser = user;
  try {
    const chains = await api("GET", "/api/chains");
    document.getElementById("cards-options").innerHTML = chains.map(c => `
      <label class="checkbox">
        <input type="checkbox" name="cards" value="${escapeHtml(c.id)}">
        ${escapeHtml(c.name)}
      </label>`).join("");
    cardsDialog.showModal();   // langelis virš puslapio
  } catch (e) {
    goHome();   // nepavyko gauti tinklų – klausimą praleidžiam
  }
}

cardsForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  // Pažymėtos varnelės: ["rimi", "lidl"]
  const cards = [...cardsForm.querySelectorAll('input[name="cards"]:checked')]
    .map(input => input.value);

  try {
    // Tas pats endpointas, kurį naudoja profilio puslapis
    const user = await api("PUT", "/api/profile", {
      first_name: newUser.first_name,
      last_name: newUser.last_name,
      loyalty_cards: cards,
    });
    localStorage.setItem("user", JSON.stringify(user));
    goHome();
  } catch (e) {
    const error = document.getElementById("cards-error");
    error.textContent = e.message;
    error.hidden = false;
  }
});

document.getElementById("cards-skip").addEventListener("click", goHome);
cardsDialog.addEventListener("cancel", goHome);   // uždarius Escape klavišu