const PAGES = [
  ["index.html", "Pagrindinis"],
  ["login.html", "Prisijungimas"],
  ["search.html", "Paieška"],
  ["lists.html", "Mano sąrašai"],
  ["compare.html", "Palyginimas"],
  ["admin.html", "Administravimas"],
];

const current = location.pathname.split("/").pop() || "index.html";

document.getElementById("nav").innerHTML = PAGES
  .map(([href, title]) =>
    `<a href="${href}" class="${href === current ? "active" : ""}">${title}</a>`)
  .join("");