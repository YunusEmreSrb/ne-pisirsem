// Haftalık menü planlayıcı sayfası — Sorumlu: Tarık Okur
// Seçilen malzemeleri /api/menu-plan'a gönderir; gelen menüyü, tasarruf özetini ve
// alışveriş listesini ekrana çizer. Malzeme seçimi diğer sayfalarla ortaktır (Secim).

const menuEl = {
  giris: document.getElementById("menu-ingredient"),
  secenekler: document.getElementById("menu-options"),
  populer: document.getElementById("menu-popular"),
  secilen: document.getElementById("menu-selected"),
  sayi: document.getElementById("menu-count"),
  gun: document.getElementById("menu-days"),
  cesitli: document.getElementById("menu-diverse"),
  olustur: document.getElementById("menu-create"),
  durum: document.getElementById("menu-status"),
  sonuc: document.getElementById("menu-result"),
  ozet: document.getElementById("menu-summary"),
  gunler: document.getElementById("menu-days-grid"),
  alisveris: document.getElementById("menu-shopping"),
  yazdir: document.getElementById("menu-print"),
};

const menuSecim = new Set(Secim.oku());     // malzeme ekranında seçilenler buraya da gelir
let tumMenuMalzemeleri = [];                // backend'den en sık kullanılan önce gelir
const MENU_POPULER = 12;                    // "Sık kullanılanlar" alanında kaç malzeme
const MENU_EN_FAZLA = 120;                  // binlerce malzemenin hepsi birden çizilmez

const trKucukHarf = (s) => s.toLocaleLowerCase("tr-TR").trim();
const menuChip = (m, secili = false) =>
  `<span class="chip${secili ? " selected" : ""}" data-m="${guvenli(m)}" tabindex="0">${guvenli(m)}</span>`;

// ---------- Malzeme seçimi (malzeme ekranıyla aynı düzen) ----------
function secimiCiz() {
  menuEl.sayi.textContent = `(${menuSecim.size})`;
  menuEl.olustur.disabled = menuSecim.size === 0;
  menuEl.secilen.innerHTML = menuSecim.size
    ? [...menuSecim].map((m) => menuChip(m, true)).join("")
    : '<span class="muted">Henüz malzeme seçilmedi.</span>';
  Secim.kaydet([...menuSecim]);
}

function secenekleriCiz() {
  const filtre = trKucukHarf(menuEl.giris.value);
  const liste = tumMenuMalzemeleri.filter((m) => !menuSecim.has(m) && trKucukHarf(m).includes(filtre));
  if (filtre) liste.sort((a, b) => trKucukHarf(b).startsWith(filtre) - trKucukHarf(a).startsWith(filtre));
  const gosterilen = liste.slice(0, MENU_EN_FAZLA);
  const kalan = liste.length - gosterilen.length;
  menuEl.secenekler.innerHTML = gosterilen.length
    ? gosterilen.map((m) => menuChip(m)).join("") +
      (kalan > 0 ? `<span class="muted small more-note">+${kalan.toLocaleString("tr-TR")} malzeme daha — aramak için yazın</span>` : "")
    : '<span class="muted">Eşleşen malzeme yok.</span>';

  const populer = tumMenuMalzemeleri.filter((m) => !menuSecim.has(m)).slice(0, MENU_POPULER);
  menuEl.populer.innerHTML = populer.length ? populer.map((m) => menuChip(m)).join("") : '<span class="muted">—</span>';
}

function hepsiniCiz() { secimiCiz(); secenekleriCiz(); }
function malzemeSec(m) { menuSecim.add(m); hepsiniCiz(); }
function malzemeCikar(m) { menuSecim.delete(m); hepsiniCiz(); }

async function malzemeListesiniYukle() {
  try {
    tumMenuMalzemeleri = (await API.malzemeler()).filter((m) => !TEMEL_MALZEMELER.has(m));
    secenekleriCiz();
  } catch (e) {
    menuEl.secenekler.innerHTML = `<span class="muted">Malzemeler yüklenemedi: ${guvenli(e.message)}</span>`;
  }
}

// ---------- Menü isteği ----------
async function menuOlustur() {
  menuEl.olustur.disabled = true;
  menuEl.durum.innerHTML = '<span class="spinner"></span> Menü hazırlanıyor…';
  try {
    const menu = await API.post("/api/menu-plan", {
      ingredients: [...menuSecim],
      days: Number(menuEl.gun.value),
      diverse: menuEl.cesitli.checked,
    });
    menuyuCiz(menu);
    menuEl.durum.textContent = "";
  } catch (e) {
    menuEl.sonuc.classList.add("hidden");
    menuEl.durum.textContent = e.message;
  } finally {
    menuEl.olustur.disabled = menuSecim.size === 0;
  }
}

// ---------- Çizim ----------
function ozetiCiz(o) {
  const tasarruf = o.saved_ingredients > 0
    ? `Sadece benzerliğe göre seçilseydi <b>${o.baseline_new_ingredients}</b> malzeme gerekecekti:
       <b class="good">${o.saved_ingredients} malzeme daha az</b> alıyorsun.`
    : `Benzerliğe göre seçimle aynı sayıda malzeme (${o.baseline_new_ingredients}); bu menü daha çeşitli.`;
  menuEl.ozet.innerHTML = `
    <div class="stat"><span class="stat-num">${o.days_planned}</span><span>gün</span></div>
    <div class="stat"><span class="stat-num">${o.new_ingredients}</span><span>alınacak malzeme</span></div>
    <div class="stat"><span class="stat-num">${o.home_ingredients_used}</span><span>evdeki malzeme kullanıldı</span></div>
    <div class="stat"><span class="stat-num">${o.reused_ingredients}</span><span>malzeme birden çok günde</span></div>
    <div class="stat"><span class="stat-num">${o.categories}</span><span>farklı yemek türü</span></div>
    <p class="menu-saving">${tasarruf}</p>`;
}

function gunKarti(g) {
  const etiket = (sinif, simge, baslik, liste) => liste.length
    ? `<p class="ing-row ${sinif}"><span title="${baslik}">${simge}</span> ${liste.join(", ")}</p>` : "";
  const tekrar = g.reused.map((r) => `${guvenli(r.ingredient)} <span class="muted small">(${guvenli(gunAdiKisa(r.bought_on))})</span>`);
  return `
    <article class="day-card">
      <div class="day-name">${guvenli(g.day_name)}</div>
      <a class="day-recipe" href="/tarif/${g.recipe.id}">${guvenli(g.recipe.name)}</a>
      <span class="badge">${guvenli(g.recipe.category)}</span>
      ${etiket("home", "🏠", "Evde var", g.from_home.map(guvenli))}
      ${etiket("reuse", "♻️", "Önceki günlerde alındı", tekrar)}
      ${etiket("buy", "🛒", "Alınacak", g.to_buy.map(guvenli))}
      ${!g.to_buy.length ? '<p class="ing-row none">Yeni malzeme gerekmiyor 🎉</p>' : ""}
      ${temelSatiri(g.basic, "ing-row basic")}
    </article>`;
}

const GUN_KISA = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"];
function gunAdiKisa(gun) {
  const hafta = Math.floor((gun - 1) / 7);
  const ad = GUN_KISA.at((gun - 1) % 7);
  return hafta ? `${hafta + 1}. hf ${ad}` : ad;
}

function alisverisiCiz(liste) {
  menuEl.alisveris.innerHTML = liste.length
    ? liste.map((a) => `
        <li>
          <label><input type="checkbox"> <b>${guvenli(a.ingredient)}</b></label>
          <span class="muted small">${a.days.map(gunAdiKisa).join(", ")}${a.days.length > 1 ? ` · ${a.days.length} günde kullanılıyor` : ""}</span>
        </li>`).join("")
    : '<li class="muted">Hiçbir şey almana gerek yok, her şey evde var 🎉</li>';
}

function menuyuCiz(menu) {
  ozetiCiz(menu.summary);
  menuEl.gunler.innerHTML = menu.days.map(gunKarti).join("");
  alisverisiCiz(menu.shopping_list);
  menuEl.sonuc.classList.remove("hidden");
  menuEl.sonuc.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ---------- Olaylar ----------
function chipOlayi(e, islem) {
  const m = e.target.dataset.m;
  if (m && (e.type === "click" || e.key === "Enter")) islem(m);
}
menuEl.giris.addEventListener("input", secenekleriCiz);
// Arama kutusunda Enter: ilk eşleşen malzemeyi seç
menuEl.giris.addEventListener("keydown", (e) => {
  if (e.key !== "Enter") return;
  e.preventDefault();
  const ilk = menuEl.secenekler.querySelector(".chip");
  if (ilk) { malzemeSec(ilk.dataset.m); menuEl.giris.value = ""; secenekleriCiz(); }
});
for (const kutu of [menuEl.secenekler, menuEl.populer]) {
  kutu.addEventListener("click", (e) => chipOlayi(e, malzemeSec));
  kutu.addEventListener("keydown", (e) => chipOlayi(e, malzemeSec));
}
menuEl.secilen.addEventListener("click", (e) => chipOlayi(e, malzemeCikar));
menuEl.secilen.addEventListener("keydown", (e) => chipOlayi(e, malzemeCikar));
menuEl.olustur.addEventListener("click", menuOlustur);
menuEl.yazdir.addEventListener("click", () => window.print());

hepsiniCiz();
malzemeListesiniYukle();
