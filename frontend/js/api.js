const API_URL = "http://localhost:8000";

async function api(method, path, body = null) {
  const headers = { "Content-Type": "application/json" };
  const token = localStorage.getItem("token");
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(API_URL + path, {
      method,
      headers,
      body: body ? JSON.stringify(body) : null,
    });
  } catch (e) {
    throw new Error("Nepavyko prisijungti prie backend'o.");
  }

  if (!response.ok) {
    // Sesija pasibaigė arba neprisijungta: išvalom senus duomenis
    if (response.status === 401) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
    }

    let detail = response.statusText;
    try {
      const data = await response.json();
      detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    } catch (e) {}
    throw new Error(`Klaida ${response.status}: ${detail}`);
  }

  if (response.status === 204) return null;
  return response.json();
}