// Tarif detay sayfası — Sorumlu: Tarık Okur
// Malzeme ekranında seçim yapıldıysa, bu tarif için eldeki ve eksik malzemeleri de gösterir.

const kutu = document.getElementById("recipe-detail");
const tarifId = Number(kutu.dataset.id);

// Malzemeler ve adımlar veritabanında satır satır tutulur
// (eski verilerde virgülle / cümle sonlarıyla ayrılmış olabilir)
function satirlaraBol(metin, adim = false) {
  if (!metin) return [];
  if (metin.includes("\n")) return metin.split("\n").map((s) => s.trim()).filter(Boolean);
  return metin.split(adim ? /(?<=[.!?])\s+/ : /,/).map((s) => s.trim()).filter(Boolean);
}

function malzemeDurumu(t) {
  const secilen = new Set(Secim.oku());
  if (!secilen.size) return "";
  const gereken = t.ingredient_list.filter((m) => !TEMEL_MALZEMELER.has(m));
  const var_ = gereken.filter((m) => secilen.has(m));
  const eksik = gereken.filter((m) => !secilen.has(m));
  return `
    <div class="stock">
      <p class="tag-ok"><b>Elinizde olan (${var_.length}):</b> ${guvenli(var_.join(", ") || "—")}</p>
      <p class="tag-missing"><b>Eksik (${eksik.length}):</b> ${eksik.length ? guvenli(eksik.join(", ")) : "Eksik malzeme yok 🎉"}</p>
      ${temelSatiri(t.ingredient_list.filter((m) => TEMEL_MALZEMELER.has(m)))}
    </div>`;
}

function favoriButonu(buton, favoride) {
  buton.textContent = favoride ? "♥ Favorilerden çıkar" : "♡ Favorilere ekle";
  buton.classList.toggle("btn-fav-active", favoride);
  buton.dataset.favori = favoride ? "1" : "0";
}

async function tarifiYukle() {
  try {
    const t = await API.tarif(tarifId);
    document.title = `${t.name} – Ne Pişirsem?`;
    const modelRozeti = t.category_source === "model"
      ? `<span class="badge badge-ml" title="Bu tarifin veri setinde kategorisi yoktu; kategori makine öğrenmesi modeliyle tahmin edildi">🤖 Kategori model tahmini</span>`
      : "";
    kutu.innerHTML = `
      <span class="badge">${guvenli(t.category)}</span> ${modelRozeti}
      <h1>${guvenli(t.name)}</h1>
      ${malzemeDurumu(t)}
      <div class="detail-grid">
        <section>
          <h2>Malzemeler</h2>
          <ul class="ingredients">${satirlaraBol(t.ingredients).map((m) => `<li>${guvenli(m)}</li>`).join("")}</ul>
        </section>
        <section>
          <h2>Hazırlanışı</h2>
          <ol class="steps">${satirlaraBol(t.instructions, true).map((a) => `<li>${guvenli(a)}</li>`).join("")}</ol>
        </section>
      </div>
      <div class="actions">
        <button class="btn" id="fav-btn"></button>
      </div>`;
    benzerTarifleriGoster(tarifId, document.getElementById("similar-box"));
    const buton = document.getElementById("fav-btn");
    favoriButonu(buton, t.is_favorite);
    buton.addEventListener("click", async () => {
      buton.disabled = true;
      try {
        if (buton.dataset.favori === "1") {
          await API.favoriSil(tarifId);
          favoriButonu(buton, false);
          bildirim("Favorilerden çıkarıldı");
        } else {
          await API.favoriEkle(tarifId);
          favoriButonu(buton, true);
          bildirim("Favorilere eklendi ♥");
        }
      } catch (e) {
        bildirim(e.message, "hata");
      } finally {
        buton.disabled = false;
      }
    });
  } catch (e) {
    kutu.innerHTML = `<p class="muted">Tarif yüklenemedi: ${guvenli(e.message)}</p>`;
  }
}

tarifiYukle();
