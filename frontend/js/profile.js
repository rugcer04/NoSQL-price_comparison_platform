// Neprisijungęs: į prisijungimo puslapį
if (!localStorage.getItem("token")) {
  location.href = "login.html";
}

const form = document.getElementById("profile-form");

async function loadProfile() {
  try {
    // Dvi užklausos vienu metu: profilis ir tinklų sąrašas
    const [user, chains] = await Promise.all([
      api("GET", "/api/auth/me"),
      api("GET", "/api/chains"),
    ]);

    form.email.value = user.email;
    form.first_name.value = user.first_name;
    form.last_name.value = user.last_name;

    // Varnelė kiekvienam tinklui; pažymėtos tos, kurių kortelę vartotojas turi
    document.getElementById("cards").innerHTML = chains.map(c => `
      <label class="checkbox">
        <input type="checkbox" name="cards" value="${escapeHtml(c.id)}"
               ${user.loyalty_cards.includes(c.id) ? "checked" : ""}>
        ${escapeHtml(c.name)}
      </label>`).join("");
  } catch (e) {
    showMessage(e.message, "error");
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  // Visų pažymėtų varnelių reikšmės: ["rimi", "maxima"]
  const cards = [...form.querySelectorAll('input[name="cards"]:checked')]
    .map(input => input.value);

  try {
    const user = await api("PUT", "/api/profile", {
      first_name: form.first_name.value,
      last_name: form.last_name.value,
      loyalty_cards: cards,
    });
    localStorage.setItem("user", JSON.stringify(user));   // atnaujinam ir išsaugotą
    showMessage("Profilis išsaugotas.", "success");
  } catch (e) {
    showMessage(e.message, "error");
  }
});

loadProfile();