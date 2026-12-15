// Ana sayfadaki kısa istatistik satırı — Sorumlu: Tarık Okur
(async () => {
  const alan = document.getElementById("stats");
  try {
    const s = await API.istatistik();
    const kategoriSayisi = Object.keys(s.categories).length;
    alan.textContent = `${s.recipe_count.toLocaleString("tr-TR")} tarif · ${kategoriSayisi} kategori · ${s.favorite_count} favori`;
  } catch {
    alan.textContent = "";
  }
})();
