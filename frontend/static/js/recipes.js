// Tarif listeleme, yemek adına göre arama ve kategori filtreleme — Sorumlu: Yunus Emre Sarıbacak
// Ana sayfadaki #recipe-list alanını doldurur. Arama ve filtre sunucu tarafında
// (/api/recipes) yapılır; büyük veri setinde sayfa sayfa ("Daha fazla göster") yüklenir.

const SAYFA_BOYUTU = 24;

const durum = { arama: "", kategori: "", offset: 0, toplam: 0, yukleniyor: false, istekNo: 0 };

const liste = document.getElementById("recipe-list");
const aramaKutusu = document.getElementById("search-input");
const kategoriSecim = document.getElementById("category-filter");
const bilgi = document.getElementById("result-info");
// Buton HTML'de yoksa (index.html henüz güncellenmediyse) burada oluşturulur
const dahaFazlaBtn = document.getElementById("load-more") || (() => {
  const b = document.createElement("button");
  b.id = "load-more";
  b.className = "btn hidden";
  b.textContent = "Daha fazla göster";
  liste.after(b);
  return b;
})();
const modal = document.getElementById("recipe-modal");
const modalIcerik = document.getElementById("modal-body");

// ---------- Veri çekme ----------
async function kategorileriYukle() {
  try {
    const kategoriler = await API.kategoriler();
    kategoriSecim.innerHTML += kategoriler
      .map((k) => `<option value="${guvenli(k)}">${guvenli(k)}</option>`)
      .join("");
  } catch (e) {
    console.error("Kategoriler yüklenemedi", e);
  }
}

// ekle=false → listeyi baştan çiz (yeni arama), ekle=true → altına ekle (daha fazla göster)
async function tarifleriYukle(ekle = false) {
  const benimIstegim = ++durum.istekNo;          // eski bir istek geç dönerse yok sayılır
  durum.yukleniyor = true;
  if (!ekle) {
    durum.offset = 0;
    liste.innerHTML = '<p class="muted">Tarifler yükleniyor…</p>';
  }
  dahaFazlaBtn.disabled = true;
  try {
    const veri = await API.tarifler({
      q: durum.arama, category: durum.kategori, limit: SAYFA_BOYUTU, offset: durum.offset,
    });
    if (benimIstegim !== durum.istekNo) return;
    durum.toplam = veri.total;
    durum.offset += veri.count;
    tarifleriListele(veri.recipes, ekle);
  } catch (e) {
    liste.innerHTML = `<p class="muted">Tarifler yüklenemedi: ${guvenli(e.message)}</p>`;
  } finally {
    durum.yukleniyor = false;
    dahaFazlaBtn.disabled = false;
  }
}

// ---------- Listeleme ----------
function tarifKarti(t) {
  const malzemeler = t.ingredient_list.slice(0, 5).join(", ") + (t.ingredient_list.length > 5 ? "…" : "");
  return `
    <article class="card" data-id="${t.id}" tabindex="0">
      <span class="badge">${guvenli(t.category)}</span>
      <h3>${guvenli(t.name)}</h3>
      <p>${guvenli(malzemeler)}</p>
    </article>`;
}

function tarifleriListele(tarifler, ekle) {
  if (!ekle) liste.innerHTML = "";
  if (!ekle && !tarifler.length) {
    liste.innerHTML = '<p class="muted">Aramanıza uygun tarif bulunamadı.</p>';
  } else {
    liste.insertAdjacentHTML("beforeend", tarifler.map(tarifKarti).join(""));
  }
  bilgi.textContent = durum.toplam
    ? `${durum.toplam} tariften ${Math.min(durum.offset, durum.toplam)} tanesi gösteriliyor`
    : "";
  dahaFazlaBtn.classList.toggle("hidden", durum.offset >= durum.toplam);
}

// ---------- Arama + kategori filtresi ----------
function yemekAra(metin) {
  durum.arama = metin.trim();
  tarifleriYukle();
}

function kategoriyeGoreFiltrele(kategori) {
  durum.kategori = kategori;
  tarifleriYukle();
}

// ---------- Tarif detayı (pencere) ----------
// Malzemeler ve adımlar veritabanında satır satır tutulur (eski verilerde virgül / cümle ile ayrılmış olabilir)
function satirlar(metin, adim = false) {
  if (!metin) return [];
  if (metin.includes("\n")) return metin.split("\n").map((s) => s.trim()).filter(Boolean);
  const ayirici = adim ? /(?<=[.!?])\s+/ : /,/;
  return metin.split(ayirici).map((s) => s.trim()).filter(Boolean);
}

function favoriButonuAyarla(buton, favoride) {
  buton.textContent = favoride ? "♥ Favorilerden çıkar" : "♡ Favorilere ekle";
  buton.classList.toggle("btn-fav-active", favoride);
  buton.dataset.favori = favoride ? "1" : "0";
}

async function tarifDetayiAc(id) {
  modalIcerik.innerHTML = '<p class="muted">Yükleniyor…</p>';
  modal.classList.remove("hidden");
  try {
    const t = await API.tarif(id);
    modalIcerik.innerHTML = `
      <span class="badge">${guvenli(t.category)}</span>
      <h2>${guvenli(t.name)}</h2>
      <h3>Malzemeler</h3>
      <ul>${satirlar(t.ingredients).map((m) => `<li>${guvenli(m)}</li>`).join("")}</ul>
      <h3>Hazırlanışı</h3>
      <ol class="steps">${satirlar(t.instructions, true).map((a) => `<li>${guvenli(a)}</li>`).join("")}</ol>
      <div class="actions">
        <a class="btn" href="/tarif/${t.id}">Tarif sayfasını aç</a>
        <button class="btn" id="fav-btn"></button>
      </div>
      <section class="similar-section">
        <h3>Bunu beğendiysen şunlara da bak</h3>
        <div id="modal-similar"></div>
      </section>`;
    // ml_ekstra.js: aynı kategoriden, malzemesi en çok benzeyen tarifler (KNN)
    if (typeof benzerTarifleriGoster === "function") {
      benzerTarifleriGoster(t.id, document.getElementById("modal-similar"), 4);
    }
    const favBtn = document.getElementById("fav-btn");
    favoriButonuAyarla(favBtn, t.is_favorite);
    favBtn.onclick = async () => {
      favBtn.disabled = true;
      try {
        if (favBtn.dataset.favori === "1") {
          await API.favoriSil(t.id);
          favoriButonuAyarla(favBtn, false);
        } else {
          await API.favoriEkle(t.id);
          favoriButonuAyarla(favBtn, true);
        }
      } finally {
        favBtn.disabled = false;
      }
    };
  } catch (e) {
    modalIcerik.innerHTML = `<p class="muted">Tarif yüklenemedi: ${guvenli(e.message)}</p>`;
  }
}

function modaliKapat() {
  modal.classList.add("hidden");
}

// ---------- Olaylar ----------
let gecikme;
aramaKutusu.addEventListener("input", () => {
  clearTimeout(gecikme);
  gecikme = setTimeout(() => yemekAra(aramaKutusu.value), 300);   // yazma bitince ara
});
kategoriSecim.addEventListener("change", () => kategoriyeGoreFiltrele(kategoriSecim.value));
dahaFazlaBtn.addEventListener("click", () => !durum.yukleniyor && tarifleriYukle(true));

liste.addEventListener("click", (e) => {
  const kart = e.target.closest(".card");
  if (kart) tarifDetayiAc(Number(kart.dataset.id));
});
liste.addEventListener("keydown", (e) => {
  const kart = e.target.closest(".card");
  if (kart && e.key === "Enter") tarifDetayiAc(Number(kart.dataset.id));
});
modal.addEventListener("click", (e) => {
  if (e.target === modal || e.target.classList.contains("modal-close")) modaliKapat();
});
document.addEventListener("keydown", (e) => e.key === "Escape" && modaliKapat());

// Adres çubuğunda ?q=... varsa (ör. başka sayfadan arama) onu kullan
const adresParam = new URLSearchParams(location.search);
if (adresParam.get("q")) {
  aramaKutusu.value = adresParam.get("q");
  durum.arama = aramaKutusu.value;
}

kategorileriYukle();
tarifleriYukle();
