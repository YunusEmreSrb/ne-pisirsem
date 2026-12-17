"""KNN öneri modeli testleri. Çalıştırma: python ml/test_recommender.py
Sorumlu: Yunus Emre Sarıbacak"""
import contextlib
import io
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recommender import TarifOnerici

# Testler indirilen büyük veriye değil, her zaman küçük örnek veriye dayanır
# (sonuçları önceden bilinen tariflerle doğru öneri yapılıp yapılmadığı kontrol edilir).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "preprocessing"))
from clean_data import ORNEK_VERI, temizle

with contextlib.redirect_stdout(io.StringIO()), tempfile.TemporaryDirectory() as _gecici:
    DF = temizle(ORNEK_VERI, os.path.join(_gecici, "ornek_temiz.csv"))
MODEL = TarifOnerici().egit(DF)


def test_en_uygun_tarif_ilk_sirada():
    assert MODEL.oner(["yumurta", "domates", "biber"])[0]["name"] == "Menemen"
    assert MODEL.oner(["mercimek", "soğan", "havuç"])[0]["name"] == "Mercimek Çorbası"


def test_eksik_malzemeler_dogru():
    menemen = MODEL.oner(["yumurta", "domates", "biber"])[0]
    assert menemen["missing"] == ["sıvı yağ"]
    assert set(menemen["matched"]) == {"yumurta", "domates", "biber"}
    assert "tuz" not in menemen["missing"]            # temel malzemeler eksik sayılmaz
    assert "tuz" in menemen["basic"]                  # ...ama kartta ayrı satırda gösterilir
    assert not set(menemen["basic"]) - {"tuz", "su", "karabiber"}


def test_siralama_benzerlige_gore():
    sonuc = MODEL.oner(["süt", "şeker", "pirinç"], k=5)
    benzerlikler = [s["similarity"] for s in sonuc]
    assert benzerlikler == sorted(benzerlikler, reverse=True)
    assert len(sonuc) <= 5


def test_farkli_yazimlar_eslesir():
    # Büyük harf, miktar ve farklı yazım olsa da aynı sonuç gelmeli
    assert MODEL.oner(["2 adet YUMURTA", "Domatesi", "sivri biber"])[0]["name"] == "Menemen"


def test_bilinmeyen_malzeme_bos_sonuc():
    assert MODEL.oner(["uzay tozu"]) == []
    assert MODEL.oner([]) == []


def test_kategori_filtresi():
    sonuc = MODEL.oner(["yumurta", "süt", "un"], k=5, kategori="Tatlı")
    assert sonuc and all(s["category"] == "Tatlı" for s in sonuc)


def test_kaydet_yukle():
    gecici = tempfile.mkdtemp()
    yol = os.path.join(gecici, "model.joblib")
    MODEL.kaydet(yol)
    yuklenen = TarifOnerici.yukle(yol)
    shutil.rmtree(gecici)
    girdi = ["kıyma", "patates", "soğan"]
    assert yuklenen.oner(girdi) == MODEL.oner(girdi)
    assert yuklenen.bir_malzeme_daha(girdi) == MODEL.bir_malzeme_daha(girdi)
    assert yuklenen.benzer_tarifler(1) == MODEL.benzer_tarifler(1)


def test_kucuk_kategoride_de_sonuc_cikar():
    # Kategori filtresi her kategoriye ayrı kurulan KNN ile yapılır
    sonuc = MODEL.oner(["un", "yumurta"], k=5, kategori="Hamur İşi")
    assert sonuc and all(s["category"] == "Hamur İşi" for s in sonuc)
    assert MODEL.oner(["un"], kategori="Olmayan Kategori") == []


def test_seyrek_matris_kullanilir():
    assert MODEL.knn._fit_X.__class__.__name__.startswith("csr")   # 74 bin tarifte bellek için
    assert MODEL.X_ikili.__class__.__name__.startswith("csr")


def test_tfidf_agirligi():
    m = TarifOnerici(agirlik="tfidf").egit(DF)
    assert m.oner(["yumurta", "domates", "biber"])[0]["name"] == "Menemen"
    # TF-IDF'te sık malzemeler daha az ağırlık alır: "un" ağırlığı "irmik"ten küçük olmalı
    idf = dict(zip(m.mlb.classes_, m.tfidf.idf_))
    assert idf["un"] < idf["irmik"]
    try:
        TarifOnerici(metrik="jaccard", agirlik="tfidf")
        assert False, "jaccard + tfidf hata vermeliydi"
    except ValueError:
        pass


def test_benzer_tarifler():
    mercimek = int(DF[DF["name"] == "Mercimek Çorbası"]["id"].iloc[0])
    benzer = MODEL.benzer_tarifler(mercimek, k=4)
    adlar = [b["name"] for b in benzer]
    assert len(benzer) == 4 and "Mercimek Çorbası" not in adlar          # kendisi önerilmez
    assert "Ezogelin Çorbası" in adlar or "Sebzeli Bulgur Çorbası" in adlar
    assert [b["similarity"] for b in benzer] == sorted([b["similarity"] for b in benzer], reverse=True)
    assert MODEL.benzer_tarifler(999999) is None
    # Benzerler her zaman aynı kategoriden gelir (tatlıya tatlı, çorbaya çorba)
    for _, t in DF.iterrows():
        if t["category"] != "Diğer":
            assert all(b["category"] == t["category"] for b in MODEL.benzer_tarifler(int(t["id"]))), t["name"]


def test_bir_malzeme_daha():
    sonuc = MODEL.bir_malzeme_daha(["süt", "şeker", "pirinç"], k=3)
    ilk = sonuc["suggestions"][0]
    assert ilk["ingredient"] == "tereyağı" and ilk["complete"] == 1       # → Pirinç Pilavı
    assert ilk["examples"][0]["name"] == "Pirinç Pilavı"
    # Kaba kuvvetle karşılaştır: öneri sayıları elle sayılanla aynı olmalı
    U = set(MODEL.normalize(["süt", "şeker", "pirinç"]))
    for s in sonuc["suggestions"]:
        tam = sum(1 for g in MODEL.tarifler["malzeme_seti"] if g & U and g - U == {s["ingredient"]})
        yakin = sum(1 for g in MODEL.tarifler["malzeme_seti"]
                    if g & U and len(g - U) == 2 and s["ingredient"] in g)
        assert (tam, yakin) == (s["complete"], s["almost"])
    assert MODEL.bir_malzeme_daha(["uzay tozu"]) == {"makeable_now": 0, "suggestions": []}


def test_simdi_yapilabilir():
    # Patates Kızartması: patates + sıvı yağ (tuz temel malzeme sayılır)
    assert MODEL.bir_malzeme_daha(["patates", "sıvı yağ"])["makeable_now"] >= 1


def test_yapilabilir_tarifler():
    secim = ["patates", "sıvı yağ", "yumurta", "süt", "un", "şeker"]
    ozet = MODEL.bir_malzeme_daha(secim)
    sonuc = MODEL.yapilabilir_tarifler(secim, limit=100)
    assert sonuc["total"] == ozet["makeable_now"] == len(sonuc["recipes"]) > 0
    U = set(MODEL.normalize(secim))
    for t in sonuc["recipes"]:                                            # gerçekten eksiksiz mi?
        gereken = MODEL.tarifler["malzeme_seti"].iloc[MODEL.id_satir[t["id"]]]
        assert gereken <= U and gereken & U
    kullanilan = [len(t["used"]) for t in sonuc["recipes"]]
    assert kullanilan == sorted(kullanilan, reverse=True)                # en çok kullanan önce
    # Sayfalama: sayfalar çakışmaz ve birleşince hepsini verir
    s1 = MODEL.yapilabilir_tarifler(secim, limit=1, offset=0)["recipes"]
    s2 = MODEL.yapilabilir_tarifler(secim, limit=100, offset=1)["recipes"]
    assert [t["id"] for t in s1 + s2] == [t["id"] for t in sonuc["recipes"]]
    assert MODEL.yapilabilir_tarifler(["uzay tozu"]) == {"total": 0, "recipes": []}


def test_daha_fazla_oneri():
    secim = ["un", "şeker", "yumurta", "süt", "tereyağı"]
    ilk8 = MODEL.oner(secim, k=8)
    otuz = MODEL.oner(secim, k=30)
    assert len(otuz) > 20                                                 # varsayılan 20 komşu sınırı aşılır
    assert [t["id"] for t in otuz[:8]] == [t["id"] for t in ilk8]        # ilk sayfa değişmez


def test_ayar_dosyasi_okunur():
    import json
    from recommender import en_iyi_ayarlar
    gecici = tempfile.mkdtemp()
    yol = os.path.join(gecici, "ayar.json")
    assert en_iyi_ayarlar(yol=yol)["agirlik"] == "ikili"                  # dosya yoksa varsayılan
    with open(yol, "w") as f:
        json.dump({"metrik": "cosine", "agirlik": "tfidf", "n_komsu": 15}, f)
    assert en_iyi_ayarlar(yol=yol) == {"metrik": "cosine", "agirlik": "tfidf", "n_komsu": 15}
    with open(yol, "w") as f:
        json.dump({"metrik": "jaccard", "agirlik": "ikili"}, f)
    assert en_iyi_ayarlar(70000, yol=yol)["metrik"] == "cosine"           # büyük veride jaccard yok
    shutil.rmtree(gecici)


def test_degerlendirme_calisir():
    import evaluate
    m = evaluate.model_kur(DF, "cosine", "ikili")
    sonuc = evaluate.degerlendir(m, 0.8, ornek=20)
    assert 0 <= sonuc["Hit@1"] <= sonuc["Hit@3"] <= sonuc["Hit@5"] <= 1 and sonuc["deneme"] > 0


def test_jaccard_metrigi_calisir():
    m = TarifOnerici(metrik="jaccard").egit(DF)
    assert m.oner(["yumurta", "domates", "biber"])[0]["name"] == "Menemen"


if __name__ == "__main__":
    testler = [f for ad, f in sorted(globals().items()) if ad.startswith("test_")]
    for t in testler:
        with contextlib.redirect_stdout(io.StringIO()):
            t()
        print(f"  ✔ {t.__name__}")
    print(f"Tüm testler geçti ✔ ({len(testler)} test)")
