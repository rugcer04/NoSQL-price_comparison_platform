// Formos laukus paverčia objektu: { email: "...", password: "..." }
function formData(form) {
  return Object.fromEntries(new FormData(form));
}

async function loginAndRedirect(email, password) {
  const result = await api("POST", "/api/auth/login", { email, password });
  localStorage.setItem("token", result.token);
  localStorage.setItem("user", JSON.stringify(result.user));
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
    await loginAndRedirect(data.email, data.password);   // iškart prijungiam
  } catch (e) {
    showMessage(e.message, "error");
  }
});