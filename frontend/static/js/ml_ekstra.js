// Makine öğrenmesi destekli ek öneri kutuları — Sorumlu: Yunus Emre Sarıbacak
//   benzerTarifleriGoster(tarifId, kutu)            → tarif sayfasındaki "Bunu beğendiysen…" bölümü
//   birMalzemeDahaGoster(malzemeler, kutu, ekle)    → malzeme ekranındaki "Bir malzeme daha alsan…" paneli
//                                                    ("N tarifi eksiksiz yapabilirsin" tıklanınca o tarifler listelenir)
// api.js'teki API.get / API.post ve guvenli() fonksiyonlarını kullanır.

async function benzerTarifleriGoster(tarifId, kutu, k = 6) {
  if (!kutu) return;
  kutu.innerHTML = '<p class="muted">Benzer tarifler aranıyor…</p>';
  try {
    const veri = await API.get(`/api/recipes/${tarifId}/similar?k=${k}`);
    if (!veri.similar.length) {
      kutu.innerHTML = '<p class="muted">Benzer tarif bulunamadı.</p>';
      return;
    }
    kutu.innerHTML = `
      <div class="similar-grid">
        ${veri.similar.map((t) => `
          <a class="similar-card" href="/tarif/${t.id}">
            <span class="badge">${guvenli(t.category)}</span>
            <strong>${guvenli(t.name)}</strong>
            <span class="similar-score" title="Malzeme benzerliği (KNN, kosinüs)">%${Math.round(t.similarity * 100)} benzer</span>
          </a>`).join("")}
      </div>`;
  } catch (e) {
    kutu.innerHTML = `<p class="muted">Benzer tarifler yüklenemedi: ${guvenli(e.message)}</p>`;
  }
}

// ekle(malzeme): kullanıcı öneriye tıklayınca malzemeyi seçime ekleyen fonksiyon (malzeme ekranından gelir)
async function birMalzemeDahaGoster(malzemeler, kutu, ekle, k = 5) {
  if (!kutu) return;
  if (!malzemeler.length) {
    kutu.classList.add("hidden");
    return;
  }
  try {
    const veri = await API.post("/api/next-ingredient", { ingredients: malzemeler, k });
    if (!veri.suggestions.length) {
      kutu.classList.add("hidden");
      return;
    }
    const simdi = veri.makeable_now
      ? `<p class="next-now">✅ Elindekilerle şu an
           <button class="link-btn makeable-link" aria-expanded="false"><b>${veri.makeable_now.toLocaleString("tr-TR")}</b> tarifi</button>
           eksiksiz yapabilirsin.</p>
         <div class="makeable-box hidden"></div>`
      : "";
    kutu.innerHTML = `
      <h3>🛒 Bir malzeme daha alsan…</h3>
      ${simdi}
      <ul class="next-list">
        ${veri.suggestions.map((s) => {
          const ornekler = s.examples.map((o) => `<a href="/tarif/${o.id}">${guvenli(o.name)}</a>`).join(", ");
          const tam = s.complete
            ? `<b>${s.complete.toLocaleString("tr-TR")}</b> tarifi eksiksiz yapabilirsin`
            : "";
          const yakin = s.almost
            ? `${tam ? ", " : ""}<b>${s.almost.toLocaleString("tr-TR")}</b> tarifte sadece 1 eksiğin kalır`
            : "";
          return `
            <li>
              <button class="chip next-chip" data-m="${guvenli(s.ingredient)}" title="Seçime ekle">+ ${guvenli(s.ingredient)}</button>
              <span>alırsan ${tam}${yakin}.</span>
              ${ornekler ? `<div class="muted small">Örn: ${ornekler}</div>` : ""}
            </li>`;
        }).join("")}
      </ul>`;
    kutu.classList.remove("hidden");
    kutu.querySelectorAll(".next-chip").forEach((b) =>
      b.addEventListener("click", () => ekle && ekle(b.dataset.m)));
    const baglanti = kutu.querySelector(".makeable-link");
    if (baglanti) {
      const liste = kutu.querySelector(".makeable-box");
      baglanti.addEventListener("click", () => {
        const acik = baglanti.getAttribute("aria-expanded") === "true";
        baglanti.setAttribute("aria-expanded", String(!acik));
        liste.classList.toggle("hidden", acik);
        if (!acik && !liste.dataset.yuklendi) yapilabilirTarifleriYukle(malzemeler, liste);
      });
    }
  } catch (e) {
    kutu.classList.add("hidden");
    console.error("Bir malzeme daha önerisi alınamadı", e);
  }
}

// "Şu an N tarifi eksiksiz yapabilirsin" listesi — 20'şer tarif, "Daha fazla göster" ile devamı gelir
const YAPILABILIR_SAYFA = 20;

async function yapilabilirTarifleriYukle(malzemeler, liste) {
  const offset = Number(liste.dataset.offset || 0);
  let buton = liste.querySelector(".makeable-more");
  if (buton) buton.disabled = true;
  else liste.innerHTML = '<p class="muted small">Yükleniyor…</p>';
  try {
    const veri = await API.post("/api/makeable", { ingredients: malzemeler, limit: YAPILABILIR_SAYFA, offset });
    if (!offset) liste.innerHTML = '<ul class="makeable-list"></ul>';
    liste.dataset.yuklendi = "1";
    liste.dataset.offset = offset + veri.recipes.length;
    liste.querySelector(".makeable-list").insertAdjacentHTML("beforeend", veri.recipes.map((t) => `
      <li>
        <a href="/tarif/${t.id}">${guvenli(t.name)}</a>
        <span class="badge">${guvenli(t.category)}</span>
        <span class="muted small">${guvenli(t.used.join(", "))}</span>
      </li>`).join(""));
    buton = liste.querySelector(".makeable-more");
    const gosterilen = Number(liste.dataset.offset);
    if (gosterilen < veri.total) {
      if (!buton) {
        liste.insertAdjacentHTML("beforeend", '<button class="btn makeable-more"></button>');
        buton = liste.querySelector(".makeable-more");
        buton.addEventListener("click", () => yapilabilirTarifleriYukle(malzemeler, liste));
      }
      buton.textContent = `Daha fazla göster (${gosterilen.toLocaleString("tr-TR")} / ${veri.total.toLocaleString("tr-TR")})`;
      buton.disabled = false;
    } else if (buton) {
      buton.remove();
    }
  } catch (e) {
    liste.innerHTML = `<p class="muted small">Tarifler yüklenemedi: ${guvenli(e.message)}</p>`;
  }
}
