// Malzeme seçme ve öneri ekranı — Sorumlu: Tarık Okur
// Kullanıcının seçtiği malzemeleri tutar, Fetch API ile Flask backend'e gönderir
// ve dönen önerileri / eksik malzemeleri ekranda dinamik olarak gösterir.

const secilenler = new Set();   // kullanıcının seçtiği malzemeler
let tumMalzemeler = [];

const el = {
  arama: document.getElementById("ingredient-search"),
  secenekler: document.getElementById("ingredient-options"),
  secilen: document.getElementById("selected-ingredients"),
  sayi: document.getElementById("selected-count"),
  btnOner: document.getElementById("btn-recommend"),
  btnTemizle: document.getElementById("btn-clear"),
  durum: document.getElementById("status"),
  sonuclar: document.getElementById("recommendations"),
};

const trKucuk = (s) => s.toLocaleLowerCase("tr-TR");

// ---------- Malzeme listesi ----------
async function malzemeleriYukle() {
  try {
    tumMalzemeler = await API.malzemeler();
    secenekleriCiz();
  } catch (e) {
    el.secenekler.innerHTML = `<span class="muted">Malzemeler yüklenemedi: ${guvenli(e.message)}</span>`;
  }
}

function secenekleriCiz() {
  const filtre = trKucuk(el.arama.value.trim());
  const liste = tumMalzemeler.filter((m) => !secilenler.has(m) && trKucuk(m).includes(filtre));
  el.secenekler.innerHTML = liste.length
    ? liste.map((m) => `<span class="chip" data-m="${guvenli(m)}">${guvenli(m)}</span>`).join("")
    : '<span class="muted">Eşleşen malzeme yok.</span>';
}

function secilenleriCiz() {
  el.sayi.textContent = `(${secilenler.size})`;
  el.btnOner.disabled = secilenler.size === 0;
  el.secilen.innerHTML = secilenler.size
    ? [...secilenler].map((m) => `<span class="chip selected" data-m="${guvenli(m)}">${guvenli(m)}</span>`).join("")
    : '<span class="muted">Henüz malzeme seçilmedi.</span>';
}

function malzemeSec(m) { secilenler.add(m); secilenleriCiz(); secenekleriCiz(); }
function malzemeCikar(m) { secilenler.delete(m); secilenleriCiz(); secenekleriCiz(); }

// ---------- Backend'e asenkron istek ----------
async function oneriIste() {
  el.durum.textContent = "Öneriler hazırlanıyor…";
  el.sonuclar.innerHTML = "";
  el.btnOner.disabled = true;
  try {
    const veri = await API.oneri([...secilenler], 5);
    onerileriCiz(veri.recommendations);
  } catch (e) {
    el.durum.textContent = "Hata: " + e.message;
  } finally {
    el.btnOner.disabled = secilenler.size === 0;
  }
}

function onerileriCiz(oneriler) {
  if (!oneriler.length) {
    el.durum.textContent = "Bu malzemelerle uygun tarif bulunamadı. Birkaç malzeme daha ekleyin.";
    return;
  }
  el.durum.textContent = `${oneriler.length} tarif bulundu (uygunluğa göre sıralı).`;
  el.sonuclar.innerHTML = oneriler.map((o) => `
    <article class="rec-card">
      <div class="rec-head">
        <h3>${guvenli(o.name)} <span class="badge">${guvenli(o.category)}</span></h3>
        <span class="score">%${Math.round(o.similarity * 100)}</span>
      </div>
      <div class="bar"><span style="width:${Math.round(o.similarity * 100)}%"></span></div>
      <p class="tag-ok"><b>Elinizde olan:</b> ${guvenli(o.matched.join(", "))}</p>
      <p class="tag-missing"><b>Eksik:</b> ${o.missing.length ? guvenli(o.missing.join(", ")) : "Eksik malzeme yok 🎉"}</p>
      <button class="link-btn" data-id="${o.id}">Tarifi göster ▾</button>
      <div class="detay hidden" id="detay-${o.id}"></div>
    </article>`).join("");
}

async function tarifDetayGoster(id, buton) {
  const kutu = document.getElementById(`detay-${id}`);
  if (!kutu.classList.contains("hidden")) {
    kutu.classList.add("hidden");
    buton.textContent = "Tarifi göster ▾";
    return;
  }
  if (!kutu.innerHTML) {
    const t = await API.tarif(id);
    kutu.innerHTML = `
      <p><b>Malzemeler:</b> ${guvenli(t.ingredients)}</p>
      <p><b>Hazırlanışı:</b> ${guvenli(t.instructions)}</p>`;
  }
  kutu.classList.remove("hidden");
  buton.textContent = "Gizle ▴";
}

// ---------- Olay dinleyicileri ----------
el.arama.addEventListener("input", secenekleriCiz);
el.secenekler.addEventListener("click", (e) => e.target.dataset.m && malzemeSec(e.target.dataset.m));
el.secilen.addEventListener("click", (e) => e.target.dataset.m && malzemeCikar(e.target.dataset.m));
el.btnOner.addEventListener("click", oneriIste);
el.btnTemizle.addEventListener("click", () => {
  secilenler.clear(); secilenleriCiz(); secenekleriCiz();
  el.sonuclar.innerHTML = "";
  el.durum.textContent = "Malzemelerinizi seçip “Tarif öner” butonuna basın.";
});
el.sonuclar.addEventListener("click", (e) => {
  if (e.target.dataset.id) tarifDetayGoster(Number(e.target.dataset.id), e.target);
});
// Arama kutusunda Enter: ilk eşleşen malzemeyi seç
el.arama.addEventListener("keydown", (e) => {
  if (e.key !== "Enter") return;
  const ilk = el.secenekler.querySelector(".chip");
  if (ilk) { malzemeSec(ilk.dataset.m); el.arama.value = ""; secenekleriCiz(); }
});

malzemeleriYukle();
