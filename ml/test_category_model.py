"""Kategori tahmin modeli testleri. Çalıştırma: python ml/test_category_model.py
Sorumlu: Kasım Can Yıldırım

Testler küçük, sonucu önceden bilinen yapay bir veriyle çalışır; gerçek veri, rapor ve model
dosyalarına dokunmaz."""
import contextlib
import io
import os
import random
import shutil
import sys
import tempfile

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import category_model as km

HAVUZ = {
    "Tatlı": (["un", "şeker", "yumurta", "süt", "kakao", "vanilya", "tereyağı", "irmik"], ["Kek", "Kurabiye", "Revani"]),
    "Çorba": (["mercimek", "soğan", "havuç", "tereyağı", "şehriye", "nane", "pirinç"], ["Çorbası"]),
    "Et Yemekleri": (["kıyma", "soğan", "biber", "domates salçası", "domates", "patates", "sarımsak"], ["Köfte", "Kebap", "Kavurma"]),
    "Salata & Meze": (["domates", "salatalık", "maydanoz", "limon", "zeytinyağı", "yoğurt"], ["Salatası", "Ezme", "Cacık"]),
}


def yapay_veri(n=400, diger=40, tohum=1):
    rnd = random.Random(tohum)
    satirlar, gercek = [], []
    for i in range(n + diger):
        kategori = rnd.choice(list(HAVUZ))
        malz, adlar = HAVUZ[kategori]
        satirlar.append({
            "id": i + 1,
            # Adların yarısı kategori hakkında ipucu vermez → kelime kuralları yetersiz kalır
            "name": (f"{rnd.choice(['Nefis', 'Kolay', 'Annemin'])} {rnd.choice(adlar)}" if rnd.random() < 0.5
                     else f"{rnd.choice(['Annemin', 'Pratik', 'Misafir'])} Tarifi {i}"),
            "category": kategori if i < n else "Diğer",
            "ingredients": "…", "instructions": "…",
            "ingredients_clean": "|".join(rnd.sample(malz, 4)),
            "category_source": "veri" if i < n else "kural",
        })
        gercek.append(kategori)
    return pd.DataFrame(satirlar), gercek


DF, GERCEK = yapay_veri()


def test_egitim_verisi_sadece_etiketliler():
    etiketli = km.egitim_verisi(DF)
    assert len(etiketli) == 400 and (etiketli["category_source"] == "veri").all()


def test_modeller_temel_cizgiyi_gecer():
    egitim, test = km.bol(km.egitim_verisi(DF))
    with contextlib.redirect_stdout(io.StringIO()):
        tablo, egitilmis, en_iyi = km.karsilastir(egitim, test, rf_agac=30)
    assert set(egitilmis) == {"Naive Bayes", "Logistic Regression", "Random Forest"}
    assert len(tablo) == 5                                   # temel çizgi + 3 model + ablasyon
    temel = tablo.iloc[0]["makro F1"]
    assert tablo.iloc[1:4]["makro F1"].min() > temel         # her model kurallardan iyi
    assert tablo.iloc[1:4]["doğruluk"].max() > 0.9


def test_digerleri_siniflandirilir_etiketliler_degismez():
    model = km.boru_hatti(km.modeller()["Logistic Regression"]).fit(
        DF[DF.category_source == "veri"][["name", "ingredients_clean"]], DF[DF.category_source == "veri"]["category"])
    yeni, ozet = km.digerleri_siniflandir(DF, model)
    assert (yeni.loc[:399, "category"] == DF.loc[:399, "category"]).all()       # etiketliler aynı
    hedef = yeni.loc[400:]
    assert set(hedef["category_source"]) <= {"model", "kural"}
    dogru = (hedef["category"] == pd.Series(GERCEK[400:], index=hedef.index)).mean()
    assert dogru > 0.9, dogru
    assert "sınıflandırıldı" in ozet


def test_calistir_rapor_ve_model_uretir():
    klasor = tempfile.mkdtemp()
    veri = os.path.join(klasor, "veri.csv.gz")
    DF.to_csv(veri, index=False)
    eski = (km.MODEL_YOLU, km.RAPOR_YOLU, km.GRAFIK_DIZINI)
    km.MODEL_YOLU = os.path.join(klasor, "model.joblib")
    km.RAPOR_YOLU = os.path.join(klasor, "rapor.md")
    km.GRAFIK_DIZINI = os.path.join(klasor, "grafikler")
    try:
        tablo, en_iyi, df = km.calistir(veri, uygula=True, rf_agac=30, sessiz=True)
        assert os.path.exists(km.MODEL_YOLU) and os.path.exists(km.RAPOR_YOLU)
        assert (pd.read_csv(veri)["category_source"] == "model").sum() > 30      # veri güncellendi
        tahmin = km.tahmin_et("Misafir Tarifi", ["un", "şeker", "kakao", "vanilya"], km.MODEL_YOLU)
        assert tahmin[0][0] == "Tatlı" and 0 < tahmin[0][1] <= 1
    finally:
        km.MODEL_YOLU, km.RAPOR_YOLU, km.GRAFIK_DIZINI = eski
        shutil.rmtree(klasor, ignore_errors=True)


if __name__ == "__main__":
    testler = [f for ad, f in sorted(globals().items()) if ad.startswith("test_")]
    for t in testler:
        with contextlib.redirect_stdout(io.StringIO()):
            t()
        print(f"  ✔ {t.__name__}")
    print(f"Tüm testler geçti ✔ ({len(testler)} test)")
