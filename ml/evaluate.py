"""
Ne Pişirsem? - KNN öneri modelinin değerlendirilmesi ve yöntem karşılaştırması
Sorumlu: Yunus Emre Sarıbacak

Yöntem (eksik malzeme simülasyonu):
  Her test tarifinden malzemelerin bir kısmı rastgele çıkarılır; kalan malzemeler
  "kullanıcının elindeki malzemeler" gibi modele verilir. Orijinal tarif önerilerin
  ilk 1 / 3 / 5 sırasında çıkıyorsa isabet sayılır (Hit@k).

Karşılaştırılan yöntemler:
  • Kosinüs + ikili (0/1) vektör
  • Kosinüs + TF-IDF ağırlıklı vektör  (sık malzemeler az, ayırt edici malzemeler çok ağırlık alır)
  • Jaccard + ikili vektör

Büyük veri setinde (74 bin tarif) adil karşılaştırma için rastgele bir alt küme
(varsayılan 15.000 tarif) üzerinde model kurulur ve bunlardan 300 tarif test edilir
(Jaccard yoğun matris gerektirdiği için tüm veri kullanılmaz).

En iyi yöntem ml/en_iyi_ayarlar.json dosyasına yazılır; uygulama bu ayarları kullanır.

Kullanım:
    python ml/evaluate.py
    python ml/evaluate.py --ornek 1000 --veri-limit 20000
Çıktılar: ml/degerlendirme_sonuclari.md, ml/grafikler/oneri_*.png, ml/en_iyi_ayarlar.json
"""

import argparse
import contextlib
import io
import json
import os
import random
import sys

import pandas as pd

ML_DIZINI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ML_DIZINI)
from recommender import AYAR_YOLU, JACCARD_EN_FAZLA, TEMEL_MALZEMELER, VERI_YOLU, TarifOnerici

SONUC_YOLU = os.path.join(ML_DIZINI, "degerlendirme_sonuclari.md")
GRAFIK_DIZINI = os.path.join(ML_DIZINI, "grafikler")
YONTEMLER = {
    "Kosinüs + ikili": {"metrik": "cosine", "agirlik": "ikili"},
    "Kosinüs + TF-IDF": {"metrik": "cosine", "agirlik": "tfidf"},
    "Jaccard + ikili": {"metrik": "jaccard", "agirlik": "ikili"},
}
KALAN_ORANLARI = [0.8, 0.6, 0.4]    # kullanıcının elinde tarifin malzemelerinin yüzde kaçı var
K_DEGERLERI = [1, 3, 5]
TEKRAR = 3                          # her tarif için kaç farklı rastgele deneme


def model_kur(df: pd.DataFrame, metrik: str, agirlik: str) -> TarifOnerici:
    with contextlib.redirect_stdout(io.StringIO()):      # eğitim mesajlarını gizle
        return TarifOnerici(n_komsu=20, metrik=metrik, agirlik=agirlik).egit(df)


def degerlendir(model: TarifOnerici, kalan_orani: float, tohum: int = 42, ornek: int = 0) -> dict:
    rnd = random.Random(tohum)
    isabet = {k: 0 for k in K_DEGERLERI}
    deneme = 0
    test_kumesi = model.tarifler
    if ornek and ornek < len(test_kumesi):
        test_kumesi = test_kumesi.sample(ornek, random_state=tohum)
    for _, tarif in test_kumesi.iterrows():
        malzemeler = sorted(tarif["malzeme_seti"] - TEMEL_MALZEMELER)
        if len(malzemeler) < 3:
            continue
        for _ in range(TEKRAR):
            n = max(1, round(len(malzemeler) * kalan_orani))
            elde = rnd.sample(malzemeler, n)
            sonuc_idler = [s["id"] for s in model.oner(elde, k=max(K_DEGERLERI))]
            for k in K_DEGERLERI:
                isabet[k] += int(tarif["id"]) in sonuc_idler[:k]
            deneme += 1
    return {f"Hit@{k}": round(isabet[k] / max(deneme, 1), 3) for k in K_DEGERLERI} | {"deneme": deneme}


def grafik_ciz(tablo: pd.DataFrame) -> list:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib yüklü değil, grafikler atlandı (pip install matplotlib)")
        return []
    os.makedirs(GRAFIK_DIZINI, exist_ok=True)
    renkler = {"Kosinüs + ikili": "#d9480f", "Kosinüs + TF-IDF": "#2f9e44", "Jaccard + ikili": "#1c7ed6"}
    fig, eksenler = plt.subplots(1, len(K_DEGERLERI), figsize=(13, 4), sharey=True)
    for ax, k in zip(eksenler, K_DEGERLERI):
        for yontem, grup in tablo.groupby("yöntem", sort=False):
            ax.plot(grup["oran"] * 100, grup[f"Hit@{k}"], marker="o", label=yontem, color=renkler.get(yontem))
        ax.set_title(f"Hit@{k}")
        ax.set_xlabel("Kullanıcının elindeki malzeme oranı (%)")
        ax.invert_xaxis()
        ax.grid(alpha=.3)
    eksenler[0].set_ylabel("İsabet oranı")
    eksenler[0].set_ylim(0, 1.05)
    eksenler[-1].legend(loc="lower left")
    fig.suptitle("Öneri modeli: yöntem karşılaştırması (orijinal tarif ilk k öneride mi?)")
    fig.tight_layout()
    yol = os.path.join(GRAFIK_DIZINI, "oneri_yontem_karsilastirma.png")
    fig.savefig(yol, dpi=130)
    plt.close(fig)
    return [yol]


def _tablo_md(df: pd.DataFrame) -> str:
    try:
        return df.to_markdown(index=False, floatfmt=".3f")
    except ImportError:
        return "```\n" + df.to_string(index=False) + "\n```"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--veri", default=VERI_YOLU)
    ap.add_argument("--ornek", type=int, default=300, help="Test edilecek tarif sayısı (0 = hepsi)")
    ap.add_argument("--veri-limit", type=int, default=15000,
                    help="Modelin kurulacağı en fazla tarif sayısı (büyük veride rastgele alt küme)")
    args = ap.parse_args()
    df = pd.read_csv(args.veri)
    toplam = len(df)
    if args.veri_limit and len(df) > args.veri_limit:
        df = df.sample(args.veri_limit, random_state=42).reset_index(drop=True)
    test_sayisi = min(args.ornek or len(df), len(df))
    print(f"Değerlendirme: {toplam} tariften {len(df)} tanesiyle model kuruldu, {test_sayisi} tarif test ediliyor…\n")

    satirlar = []
    for yontem, ayar in YONTEMLER.items():
        model = model_kur(df, **ayar)
        for oran in KALAN_ORANLARI:
            sonuc = degerlendir(model, oran, ornek=args.ornek)
            satirlar.append({"yöntem": yontem, "oran": oran} | sonuc)
            print(f"  {yontem:<18} elde %{int(oran * 100)}: " +
                  "  ".join(f"Hit@{k}={sonuc[f'Hit@{k}']:.3f}" for k in K_DEGERLERI))
    tablo = pd.DataFrame(satirlar)

    ortalama = tablo.groupby("yöntem", sort=False)[[f"Hit@{k}" for k in K_DEGERLERI]].mean().round(3)
    sirali = ortalama.sort_values(["Hit@3", "Hit@1"], ascending=False)
    en_iyi = sirali.index[0]
    not_metni = ""
    if YONTEMLER[en_iyi]["metrik"] == "jaccard" and toplam > JACCARD_EN_FAZLA:
        yedek = next(y for y in sirali.index if YONTEMLER[y]["metrik"] != "jaccard")
        not_metni = (f"Jaccard en iyi sonucu verdi ama {toplam} tariflik tüm veride yoğun matris gerektirdiği "
                     f"için uygulamada ikinci en iyi yöntem ({yedek}) kullanılır.")
        en_iyi = yedek
    print("\nYöntem ortalamaları:\n", ortalama.to_string())
    print(f"\nSeçilen yöntem (en yüksek ortalama Hit@3): {en_iyi}")
    if not_metni:
        print(not_metni)

    with open(AYAR_YOLU, "w", encoding="utf-8") as f:
        json.dump(YONTEMLER[en_iyi] | {"n_komsu": 20}, f, ensure_ascii=False, indent=2)
    print(f"Uygulamanın kullanacağı ayarlar kaydedildi: {AYAR_YOLU}")

    grafik_ciz(tablo)
    goster = tablo.assign(**{"eldeki malzeme oranı": tablo["oran"].map(lambda o: f"%{int(o * 100)}")}) \
                  .drop(columns="oran")[["yöntem", "eldeki malzeme oranı"] + [f"Hit@{k}" for k in K_DEGERLERI] + ["deneme"]]
    with open(SONUC_YOLU, "w", encoding="utf-8") as f:
        f.write("# Öneri Modeli (KNN) Değerlendirme Sonuçları\n\n")
        f.write(f"Veri: {toplam} tariften {len(df)} tanesiyle model kuruldu, {test_sayisi} tarif test edildi. "
                "Her tariften malzemelerin bir kısmı rastgele çıkarıldı, kalanlarla öneri istendi; "
                "orijinal tarif ilk k öneride ise isabet sayıldı (Hit@k).\n\n")
        f.write("## Ayrıntılı sonuçlar\n\n" + _tablo_md(goster) + "\n\n")
        f.write("## Yöntem ortalamaları\n\n" + _tablo_md(ortalama.reset_index()) + "\n\n")
        f.write(f"**Seçilen yöntem:** {en_iyi} → `ml/en_iyi_ayarlar.json`\n\n")
        if not_metni:
            f.write(not_metni + "\n\n")
        f.write("![Yöntem karşılaştırması](grafikler/oneri_yontem_karsilastirma.png)\n\n")
        f.write("**TF-IDF neden?** İkili vektörde her malzeme eşit sayılır; TF-IDF'te \"un, şeker, yumurta\" "
                "gibi binlerce tarifte geçen malzemelerin ağırlığı azalır, \"safran, enginar\" gibi ayırt edici "
                "malzemelerin ağırlığı artar.\n\n")
        f.write("**Sınırlılık:** Ayrı bir test kümesi yoktur; test edilen tarif modelde dururken, malzemelerinin "
                "bir kısmı çıkarılarak aranır. Bu nedenle Hit@k, görülmemiş tarifler için değil, eksik malzemeyle "
                "bilinen tarifi geri bulma başarısını ölçer. Veri setinde adı ve malzemeleri neredeyse aynı olan "
                "tarifler bulunduğundan, orijinal tarifin yerine bir benzeri öne geçebilir; bu, skorları gerçek "
                "öneri kalitesine göre düşük gösterebilir.\n")
    print(f"Sonuçlar kaydedildi: {SONUC_YOLU}")


if __name__ == "__main__":
    main()
