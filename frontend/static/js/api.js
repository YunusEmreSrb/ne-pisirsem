// Backend ile iletişim için ortak Fetch API yardımcıları — Sorumlu: Tarık Okur
// Tüm sayfalar backend'e bu fonksiyonlar üzerinden istek gönderir.

const API = {
  async get(yol) {
    const yanit = await fetch(yol);
    if (!yanit.ok) throw new Error(`İstek başarısız (${yanit.status}): ${yol}`);
    return yanit.json();
  },

  async post(yol, govde) {
    const yanit = await fetch(yol, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(govde),
    });
    const veri = await yanit.json();
    if (!yanit.ok) throw new Error(veri.error || `İstek başarısız (${yanit.status})`);
    return veri;
  },

  async del(yol) {
    const yanit = await fetch(yol, { method: "DELETE" });
    return yanit.json();
  },

  tarifler: (params = {}) => API.get("/api/recipes?" + new URLSearchParams(params)),
  tarif: (id) => API.get(`/api/recipes/${id}`),
  kategoriler: () => API.get("/api/categories"),
  malzemeler: () => API.get("/api/ingredients"),
  oneri: (malzemeler, k = 5) => API.post("/api/recommend", { ingredients: malzemeler, k }),
  favoriEkle: (id) => API.post("/api/favorites", { recipe_id: id }),
};

// XSS'e karşı metni güvenli hale getirir (innerHTML kullanırken)
function guvenli(metin) {
  const d = document.createElement("div");
  d.textContent = metin ?? "";
  return d.innerHTML;
}
