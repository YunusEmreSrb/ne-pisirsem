// Tarif listeleme, yemek adına göre arama ve kategori filtreleme — Sorumlu: Yunus Emre Sarıbacak
// Ana sayfadaki #recipe-list alanını doldurur.

let tumTarifler = [];

const liste = document.getElementById("recipe-list");
const aramaKutusu = document.getElementById("search-input");
const kategoriSecim = document.getElementById("category-filter");
const bilgi = document.getElementById("result-info");
const modal = document.getElementById("recipe-modal");
const modalIcerik = document.getElementById("modal-body");

// Türkçe karakterlere uygun küçük harf (İ→i, I→ı)
const kucukHarf = (s) => (s || "").toLocaleLowerCase("tr-TR");

// ---------- Veri çekme ----------
async function tarifleriYukle() {
  try {
    const veri = await API.tarifler({ limit: 100 });
    tumTarifler = veri.recipes;
    tarifleriListele(tumTarifler);
  } catch (e) {
    liste.innerHTML = `<p class="muted">Tarifler yüklenemedi: ${guvenli(e.message)}</p>`;
  }
}

async function kategorileriYukle() {
  const kategoriler = await API.kategoriler();
  kategoriSecim.innerHTML += kategoriler
    .map((k) => `<option value="${guvenli(k)}">${guvenli(k)}</option>`)
    .join("");
}

// ---------- Listeleme ----------
function tarifleriListele(tarifler) {
  bilgi.textContent = `${tarifler.length} tarif gösteriliyor`;
  if (!tarifler.length) {
    liste.innerHTML = '<p class="muted">Aramanıza uygun tarif bulunamadı.</p>';
    return;
  }
  liste.innerHTML = tarifler.map((t) => `
    <article class="card" data-id="${t.id}">
      <span class="badge">${guvenli(t.category)}</span>
      <h3>${guvenli(t.name)}</h3>
      <p>${guvenli(t.ingredient_list.slice(0, 5).join(", "))}${t.ingredient_list.length > 5 ? "…" : ""}</p>
    </article>`).join("");
}

// ---------- Arama + kategori filtresi ----------
function yemekAra(tarifler, metin) {
  const aranan = kucukHarf(metin.trim());
  if (!aranan) return tarifler;
  return tarifler.filter((t) => kucukHarf(t.name).includes(aranan));
}

function kategoriyeGoreFiltrele(tarifler, kategori) {
  return kategori ? tarifler.filter((t) => t.category === kategori) : tarifler;
}

function filtreleriUygula() {
  let sonuc = yemekAra(tumTarifler, aramaKutusu.value);
  sonuc = kategoriyeGoreFiltrele(sonuc, kategoriSecim.value);
  tarifleriListele(sonuc);
}

// ---------- Tarif detayı ----------
async function tarifDetayiAc(id) {
  const t = await API.tarif(id);
  modalIcerik.innerHTML = `
    <span class="badge">${guvenli(t.category)}</span>
    <h2>${guvenli(t.name)}</h2>
    <h3>Malzemeler</h3>
    <ul>${t.ingredients.split(",").map((m) => `<li>${guvenli(m.trim())}</li>`).join("")}</ul>
    <h3>Hazırlanışı</h3>
    <p>${guvenli(t.instructions)}</p>
    <button class="btn" id="fav-btn">♡ Favorilere ekle</button>`;
  document.getElementById("fav-btn").onclick = async (e) => {
    await API.favoriEkle(t.id);
    e.target.textContent = "♥ Favorilerde";
    e.target.disabled = true;
  };
  modal.classList.remove("hidden");
}

// ---------- Olaylar ----------
let gecikme;
aramaKutusu.addEventListener("input", () => {
  clearTimeout(gecikme);
  gecikme = setTimeout(filtreleriUygula, 200);   // her tuşta değil, yazma bitince ara
});
kategoriSecim.addEventListener("change", filtreleriUygula);
liste.addEventListener("click", (e) => {
  const kart = e.target.closest(".card");
  if (kart) tarifDetayiAc(Number(kart.dataset.id));
});
modal.addEventListener("click", (e) => {
  if (e.target === modal || e.target.classList.contains("modal-close")) modal.classList.add("hidden");
});
document.addEventListener("keydown", (e) => e.key === "Escape" && modal.classList.add("hidden"));

kategorileriYukle();
tarifleriYukle();
