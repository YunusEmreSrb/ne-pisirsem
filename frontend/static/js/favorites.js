// Favori tarifler sayfası — Sorumlu: Tarık Okur
const favListe = document.getElementById("favorite-list");
const favBilgi = document.getElementById("fav-info");
const favBos = document.getElementById("fav-empty");

function favKarti(t) {
  const tarih = t.favorited_at ? new Date(t.favorited_at.replace(" ", "T")).toLocaleDateString("tr-TR") : "";
  return `
    <article class="card fav-card" data-id="${t.id}">
      <span class="badge">${guvenli(t.category)}</span>
      <h3><a href="/tarif/${t.id}">${guvenli(t.name)}</a></h3>
      <p>${guvenli(t.ingredient_list.slice(0, 6).join(", "))}${t.ingredient_list.length > 6 ? "…" : ""}</p>
      <div class="card-foot">
        <span class="muted small">${tarih ? "Eklendi: " + tarih : ""}</span>
        <button class="link-btn danger" data-action="sil">Kaldır ✕</button>
      </div>
    </article>`;
}

function bilgiGuncelle() {
  const n = favListe.querySelectorAll(".fav-card").length;
  favBilgi.textContent = n ? `${n} favori tarif` : "";
  favBos.classList.toggle("hidden", n > 0);
}

async function favorileriYukle() {
  try {
    const favoriler = await API.favoriler();
    favListe.innerHTML = favoriler.map(favKarti).join("");
  } catch (e) {
    favBilgi.textContent = "Favoriler yüklenemedi: " + e.message;
    return;
  }
  bilgiGuncelle();
}

favListe.addEventListener("click", async (e) => {
  const buton = e.target.closest('[data-action="sil"]');
  if (!buton) return;
  const kart = buton.closest(".fav-card");
  buton.disabled = true;
  try {
    await API.favoriSil(Number(kart.dataset.id));
    kart.remove();
    bilgiGuncelle();
    bildirim("Favorilerden çıkarıldı");
  } catch (err) {
    buton.disabled = false;
    bildirim(err.message, "hata");
  }
});

favorileriYukle();
