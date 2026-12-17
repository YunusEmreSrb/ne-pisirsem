// Backend ile iletişim için ortak Fetch API yardımcıları — Sorumlu: Tarık Okur
// Tüm sayfalar backend'e bu fonksiyonlar üzerinden istek gönderir.

const API = {
  async istek(yol, secenekler = {}) {
    let yanit;
    try {
      yanit = await fetch(yol, secenekler);
    } catch {
      throw new Error("Sunucuya ulaşılamadı. Flask uygulaması çalışıyor mu?");
    }
    const veri = await yanit.json().catch(() => ({}));
    if (!yanit.ok) throw new Error(veri.error || `İstek başarısız (${yanit.status})`);
    return veri;
  },

  get: (yol) => API.istek(yol),
  post: (yol, govde) => API.istek(yol, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(govde),
  }),
  del: (yol) => API.istek(yol, { method: "DELETE" }),

  // Tarifler
  tarifler: (params = {}) => API.get("/api/recipes?" + new URLSearchParams(params)),
  tarif: (id) => API.get(`/api/recipes/${id}`),
  kategoriler: () => API.get("/api/categories"),
  malzemeler: () => API.get("/api/ingredients"),
  istatistik: () => API.get("/api/stats"),

  // Öneri
  oneri: (malzemeler, k = 5, kategori = "") =>
    API.post("/api/recommend", { ingredients: malzemeler, k, category: kategori }),

  yapilabilir: (malzemeler, limit = 20, offset = 0) =>
    API.post("/api/makeable", { ingredients: malzemeler, limit, offset }),

  // Favoriler
  favoriler: () => API.get("/api/favorites"),
  favoriEkle: (id) => API.post("/api/favorites", { recipe_id: id }),
  favoriSil: (id) => API.del(`/api/favorites/${id}`),
};

// Kullanıcının seçtiği malzemeler sayfalar arasında kaybolmasın diye
// tarayıcı oturumunda saklanır (malzeme ekranı → tarif sayfası → geri).
const Secim = {
  ANAHTAR: "nePisirsem.secilenMalzemeler",
  oku() {
    try { return JSON.parse(sessionStorage.getItem(this.ANAHTAR)) || []; } catch { return []; }
  },
  kaydet(liste) {
    try { sessionStorage.setItem(this.ANAHTAR, JSON.stringify(liste)); } catch { /* gizli sekme vb. */ }
  },
};

// Her evde var sayılan, eksik listesinde gösterilmeyen malzemeler (modelle aynı)
const TEMEL_MALZEMELER = new Set(["tuz", "su", "karabiber"]);

// Tarifte geçen temel malzemeleri ayrı, nötr bir satırda gösterir; yoksa satır çıkmaz
function temelSatiri(temel, sinif = "tag-basic") {
  return temel?.length
    ? `<p class="${sinif}"><b>Temel malzemeler (evde var sayıldı):</b> ${guvenli(temel.join(", "))}</p>` : "";
}

// XSS'e karşı metni güvenli hale getirir (innerHTML kullanırken). Tırnaklar da kaçırıldığı için
// öznitelik değerlerinde (data-m="…", value="…") de kullanılabilir; tarayıcı okurken geri çözer.
const HTML_KACIS = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
function guvenli(metin) {
  return String(metin ?? "").replace(/[&<>"']/g, (c) => HTML_KACIS[c]);
}

// Ekranın altında kısa süreli bilgi mesajı gösterir
function bildirim(mesaj, tur = "ok") {
  const kutu = document.getElementById("toast");
  if (!kutu) return;
  kutu.textContent = mesaj;
  kutu.className = `toast show ${tur}`;
  clearTimeout(bildirim.zaman);
  bildirim.zaman = setTimeout(() => (kutu.className = "toast"), 2500);
}
