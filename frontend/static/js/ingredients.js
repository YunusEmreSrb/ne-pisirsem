// Malzeme seçme ve öneri ekranı — Sorumlu: Tarık Okur
// Kullanıcının seçtiği malzemeleri tutar, Fetch API ile Flask backend'e gönderir
// ve dönen önerileri, eksik malzemeleri ve tarif ayrıntılarını dinamik olarak gösterir.

const secilenler = new Set(Secim.oku());   // önceki seçim (sayfa değiştirip dönünce) korunur
let tumMalzemeler = [];          // backend'den en sık kullanılan önce gelecek şekilde sıralı
const POPULER_SAYISI = 12;       // "Sık kullanılanlar" alanında gösterilecek malzeme sayısı
const EN_FAZLA_SECENEK = 120;    // gerçek veri setinde binlerce malzeme var; hepsi birden çizilmez

const el = {
  arama: document.getElementById("ingredient-search"),
  secenekler: document.getElementById("ingredient-options"),
  populer: document.getElementById("popular-ingredients"),
  secilen: document.getElementById("selected-ingredients"),
  sayi: document.getElementById("selected-count"),
  kategori: document.getElementById("rec-category"),
  btnOner: document.getElementById("btn-recommend"),
  btnTemizle: document.getElementById("btn-clear"),
  durum: document.getElementById("status"),
  sonuclar: document.getElementById("recommendations"),
  sonraki: document.getElementById("next-ingredient"),
  dahaFazla: document.getElementById("btn-more-recs"),
};

const ONERI_SAYFA = 8;      // her seferde kaç öneri daha gösterileceği
const EN_FAZLA_ONERI = 100;
let oneriSayisi = ONERI_SAYFA;

const trKucuk = (s) => s.toLocaleLowerCase("tr-TR");
const chip = (m, secili = false) =>
  `<span class="chip${secili ? " selected" : ""}" data-m="${guvenli(m)}" tabindex="0">${guvenli(m)}</span>`;

// ---------- Malzeme listesi ----------
async function malzemeleriYukle() {
  try {
    const [malzemeler, kategoriler] = await Promise.all([API.malzemeler(), API.kategoriler()]);
    tumMalzemeler = malzemeler.filter((m) => !TEMEL_MALZEMELER.has(m));
    el.kategori.innerHTML += kategoriler.map((k) => `<option>${guvenli(k)}</option>`).join("");
    hepsiniCiz();
  } catch (e) {
    el.secenekler.innerHTML = `<span class="muted">Malzemeler yüklenemedi: ${guvenli(e.message)}</span>`;
  }
}

function secenekleriCiz() {
  const filtre = trKucuk(el.arama.value.trim());
  const liste = tumMalzemeler.filter((m) => !secilenler.has(m) && trKucuk(m).includes(filtre));
  // Aranan kelimeyle başlayanlar önce
  if (filtre) liste.sort((a, b) => trKucuk(b).startsWith(filtre) - trKucuk(a).startsWith(filtre));
  const gosterilen = liste.slice(0, EN_FAZLA_SECENEK);
  const kalan = liste.length - gosterilen.length;
  el.secenekler.innerHTML = gosterilen.length
    ? gosterilen.map((m) => chip(m)).join("") +
      (kalan > 0 ? `<span class="muted small more-note">+${kalan.toLocaleString("tr-TR")} malzeme daha — aramak için yazın</span>` : "")
    : '<span class="muted">Eşleşen malzeme yok.</span>';

  const populer = tumMalzemeler.filter((m) => !secilenler.has(m)).slice(0, POPULER_SAYISI);
  el.populer.innerHTML = populer.length ? populer.map((m) => chip(m)).join("") : '<span class="muted">—</span>';
}

function secilenleriCiz() {
  el.sayi.textContent = `(${secilenler.size})`;
  el.btnOner.disabled = secilenler.size === 0;
  el.secilen.innerHTML = secilenler.size
    ? [...secilenler].map((m) => chip(m, true)).join("")
    : '<span class="muted">Henüz malzeme seçilmedi.</span>';
  Secim.kaydet([...secilenler]);
}

function hepsiniCiz() { secilenleriCiz(); secenekleriCiz(); }
function malzemeSec(m) { secilenler.add(m); hepsiniCiz(); }
function malzemeCikar(m) { secilenler.delete(m); hepsiniCiz(); }

// ---------- Backend'e asenkron istek ----------
// dahaFazla=true → aynı seçimle 8 öneri daha getirir (liste yeniden çizilir, kaydırma yeri korunur)
async function oneriIste(dahaFazla = false) {
  oneriSayisi = dahaFazla ? Math.min(oneriSayisi + ONERI_SAYFA, EN_FAZLA_ONERI) : ONERI_SAYFA;
  if (dahaFazla) {
    el.dahaFazla.disabled = true;
    el.dahaFazla.textContent = "Yükleniyor…";
  } else {
    el.durum.innerHTML = '<span class="spinner"></span> Öneriler hazırlanıyor…';
    el.sonuclar.innerHTML = "";
    el.dahaFazla.classList.add("hidden");
  }
  el.btnOner.disabled = true;
  try {
    const veri = await API.oneri([...secilenler], oneriSayisi, el.kategori.value);
    onerileriCiz(veri.recommendations);
    // İstenen kadar öneri geldiyse daha fazlası olabilir
    el.dahaFazla.classList.toggle("hidden", veri.count < oneriSayisi || oneriSayisi >= EN_FAZLA_ONERI);
    if (!dahaFazla) {
      // "Bir malzeme daha alsan…": öneriye tıklanınca malzeme seçime eklenip öneriler yenilenir
      birMalzemeDahaGoster([...secilenler], el.sonraki, (m) => { malzemeSec(m); oneriIste(); });
    }
  } catch (e) {
    el.durum.textContent = "Hata: " + e.message;
  } finally {
    el.btnOner.disabled = secilenler.size === 0;
    el.dahaFazla.disabled = false;
    el.dahaFazla.textContent = "Daha fazla öneri göster";
  }
}

function oneriKarti(o) {
  const yuzde = Math.round(o.similarity * 100);
  return `
    <article class="rec-card" data-id="${o.id}">
      <div class="rec-head">
        <h3><a href="/tarif/${o.id}">${guvenli(o.name)}</a> <span class="badge">${guvenli(o.category)}</span></h3>
        <span class="score" title="Benzerlik">%${yuzde}</span>
      </div>
      <div class="bar"><span style="width:${yuzde}%"></span></div>
      <p class="tag-ok"><b>Elinizde olan (${o.matched.length}):</b> ${guvenli(o.matched.join(", "))}</p>
      <p class="tag-missing"><b>Eksik (${o.missing.length}):</b>
        ${o.missing.length ? guvenli(o.missing.join(", ")) : "Eksik malzeme yok, hemen yapabilirsiniz 🎉"}</p>
      ${temelSatiri(o.basic)}
      <div class="rec-actions">
        <button class="link-btn" data-action="detay">Tarifi göster ▾</button>
        <button class="link-btn fav ${o.is_favorite ? "active" : ""}" data-action="favori">
          ${o.is_favorite ? "♥ Favoride" : "♡ Favoriye ekle"}</button>
      </div>
      <div class="detay hidden"></div>
    </article>`;
}

function onerileriCiz(oneriler) {
  if (!oneriler.length) {
    el.durum.textContent = "Bu malzemelerle uygun tarif bulunamadı. Birkaç malzeme daha ekleyin ya da kategoriyi değiştirin.";
    return;
  }
  const hazir = oneriler.filter((o) => !o.missing.length).length;
  el.durum.textContent = `En uygun ${oneriler.length} öneri gösteriliyor (benzerliğe göre sıralı)` +
    (hazir ? ` · bunların ${hazir} tanesinde eksik malzeme yok` : "");
  el.sonuclar.innerHTML = oneriler.map(oneriKarti).join("");
}

async function tarifDetayGoster(kart, buton) {
  const kutu = kart.querySelector(".detay");
  if (!kutu.classList.contains("hidden")) {
    kutu.classList.add("hidden");
    buton.textContent = "Tarifi göster ▾";
    return;
  }
  if (!kutu.innerHTML) {
    kutu.innerHTML = '<p class="muted">Yükleniyor…</p>';
    try {
      const t = await API.tarif(kart.dataset.id);
      kutu.innerHTML = `
        <p><b>Malzemeler:</b> ${guvenli(t.ingredients.split("\n").join(", "))}</p>
        <p><b>Hazırlanışı:</b> ${guvenli(t.instructions.split("\n").join(" "))}</p>
        <a href="/tarif/${t.id}" class="link-btn">Tarif sayfasına git →</a>`;
    } catch (e) {
      kutu.innerHTML = `<p class="muted">Yüklenemedi: ${guvenli(e.message)}</p>`;
    }
  }
  kutu.classList.remove("hidden");
  buton.textContent = "Gizle ▴";
}

async function favoriDegistir(kart, buton) {
  const id = Number(kart.dataset.id);
  const favoride = buton.classList.contains("active");
  buton.disabled = true;
  try {
    if (favoride) {
      await API.favoriSil(id);
      bildirim("Favorilerden çıkarıldı");
    } else {
      await API.favoriEkle(id);
      bildirim("Favorilere eklendi ♥");
    }
    buton.classList.toggle("active", !favoride);
    buton.textContent = favoride ? "♡ Favoriye ekle" : "♥ Favoride";
  } catch (e) {
    bildirim(e.message, "hata");
  } finally {
    buton.disabled = false;
  }
}

// ---------- Olay dinleyicileri ----------
function chipTiklama(e, islem) {
  const m = e.target.dataset.m;
  if (m && (e.type === "click" || e.key === "Enter")) islem(m);
}
el.arama.addEventListener("input", secenekleriCiz);
for (const kutu of [el.secenekler, el.populer]) {
  kutu.addEventListener("click", (e) => chipTiklama(e, malzemeSec));
  kutu.addEventListener("keydown", (e) => chipTiklama(e, malzemeSec));
}
el.secilen.addEventListener("click", (e) => chipTiklama(e, malzemeCikar));
el.secilen.addEventListener("keydown", (e) => chipTiklama(e, malzemeCikar));
el.btnOner.addEventListener("click", () => oneriIste());
el.dahaFazla.addEventListener("click", () => oneriIste(true));
el.btnTemizle.addEventListener("click", () => {
  secilenler.clear();
  hepsiniCiz();
  el.sonuclar.innerHTML = "";
  el.sonraki.classList.add("hidden");
  el.dahaFazla.classList.add("hidden");
  el.durum.textContent = "Malzemelerinizi seçip “Tarif öner” butonuna basın.";
});
el.sonuclar.addEventListener("click", (e) => {
  const buton = e.target.closest("[data-action]");
  if (!buton) return;
  const kart = buton.closest(".rec-card");
  if (buton.dataset.action === "detay") tarifDetayGoster(kart, buton);
  if (buton.dataset.action === "favori") favoriDegistir(kart, buton);
});
// Arama kutusunda Enter: ilk eşleşen malzemeyi seç
el.arama.addEventListener("keydown", (e) => {
  if (e.key !== "Enter") return;
  const ilk = el.secenekler.querySelector(".chip");
  if (ilk) { malzemeSec(ilk.dataset.m); el.arama.value = ""; secenekleriCiz(); }
});

malzemeleriYukle();
