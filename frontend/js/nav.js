// Kas prisijungęs (išsaugota prisijungiant, login.js)
const currentUser = JSON.parse(localStorage.getItem("user") || "null");

// Puslapiai priklauso nuo to, ar prisijungęs ir kokia rolė
const PAGES = [
  ["index.html", "Pagrindinis"],
  ["search.html", "Paieška"],
  ["lists.html", "Mano sąrašai"],
  ["compare.html", "Palyginimas"],
];
if (currentUser) {
  PAGES.push(["profile.html", "Profilis"]);
}
if (currentUser && currentUser.role === "admin") {
  PAGES.push(["admin.html", "Administravimas"]);
  PAGES.push(["reports.html", "Kainų ataskaitos"]);
}
if (!currentUser) {
  PAGES.push(["login.html", "Prisijungimas"]);
}

const currentPage = location.pathname.split("/").pop() || "index.html";
const nav = document.getElementById("nav");

nav.innerHTML = PAGES
  .map(([href, title]) =>
    `<a href="${href}" class="${href === currentPage ? "active" : ""}">${title}</a>`)
  .join("");

// Dešinėje: vardas ir „Atsijungti“
if (currentUser) {
  const name = document.createElement("span");
  name.className = "nav-user";
  name.textContent = currentUser.first_name;   // textContent: saugu, ne HTML
  nav.appendChild(name);

  const logout = document.createElement("a");
  logout.href = "#";
  logout.textContent = "Atsijungti";
  logout.addEventListener("click", async (event) => {
    event.preventDefault();
    try {
      await api("POST", "/api/auth/logout");   // ištrina sesiją Redis'e
    } catch (e) {
      // net jei nepavyko (pvz., sesija jau pasibaigusi), vis tiek atsijungiam
    }
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    location.href = "login.html";
  });
  nav.appendChild(logout);
}