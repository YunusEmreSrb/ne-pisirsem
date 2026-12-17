"""Haftalık menü planlayıcı testleri. Çalıştırma: python ml/test_menu_planlayici.py
Sorumlu: Tarık Okur

Testler sonuçları önceden bilinen küçük örnek veriyle çalışır."""
import contextlib
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ml.menu_planlayici import (alinacak_malzeme_sayisi, aday_tarifler, gun_adi, haftalik_menu, maliyet)
from ml.recommender import TEMEL_MALZEMELER, TarifOnerici
from preprocessing.clean_data import ORNEK_VERI, temizle

with contextlib.redirect_stdout(io.StringIO()), tempfile.TemporaryDirectory() as _klasor:
    DF = temizle(ORNEK_VERI, os.path.join(_klasor, "ornek.csv"))
    MODEL = TarifOnerici().egit(DF)
SECIM = ["yumurta", "domates", "peynir", "patates", "soğan", "un"]
MENU = haftalik_menu(MODEL, SECIM)


def tarif_malzemeleri(tarif_id):
    return MODEL.tarifler["malzeme_seti"].iloc[MODEL.id_satir[tarif_id]]


def test_yedi_gun_farkli_tarif():
    assert len(MENU["days"]) == 7
    assert [g["day_name"] for g in MENU["days"]] == ["Pazartesi", "Salı", "Çarşamba", "Perşembe",
                                                       "Cuma", "Cumartesi", "Pazar"]
    idler = [g["recipe"]["id"] for g in MENU["days"]]
    assert len(set(idler)) == 7                                   # aynı tarif iki kez yok


def test_her_malzeme_bir_gruba_ait():
    """Her günün malzemeleri = evden ∪ önceki günlerden ∪ alınacak (çakışmasız)."""
    alinanlar = set()
    for g in MENU["days"]:
        evden, tekrar, yeni = set(g["from_home"]), {r["ingredient"] for r in g["reused"]}, set(g["to_buy"])
        assert evden | tekrar | yeni == tarif_malzemeleri(g["recipe"]["id"])
        assert not (evden & tekrar) and not (evden & yeni) and not (tekrar & yeni)
        assert evden <= set(SECIM)
        assert tekrar <= alinanlar                                 # sadece önceki günlerde alınanlar
        assert all(r["bought_on"] < g["day"] for r in g["reused"])
        assert not (yeni & alinanlar)                              # aynı malzeme iki kez alınmaz
        alinanlar |= yeni


def test_alisveris_listesi_tutarli():
    alinacaklar = {m for g in MENU["days"] for m in g["to_buy"]}
    liste = {a["ingredient"]: a["days"] for a in MENU["shopping_list"]}
    assert set(liste) == alinacaklar
    assert MENU["summary"]["new_ingredients"] == len(alinacaklar)
    for m, gunler in liste.items():                                # liste doğru günleri gösteriyor mu?
        assert gunler == [g["day"] for g in MENU["days"] if m in tarif_malzemeleri(g["recipe"]["id"])]
    assert not (alinacaklar & TEMEL_MALZEMELER)                    # tuz, su alınmaz


def test_algoritma_benzerlik_sirasindan_kotu_degil():
    o = MENU["summary"]
    assert o["new_ingredients"] <= o["baseline_new_ingredients"]
    assert o["saved_ingredients"] == o["baseline_new_ingredients"] - o["new_ingredients"]
    assert o["saved_ingredients"] > 0                              # örnek veride gerçek tasarruf var


def test_malzemeler_gunler_arasinda_paylasiliyor():
    assert MENU["summary"]["reused_ingredients"] >= 2
    assert any(g["reused"] for g in MENU["days"])


def test_cesitlilik():
    cesitli = haftalik_menu(MODEL, SECIM, farkli_kategori=True)
    cesitsiz = haftalik_menu(MODEL, SECIM, farkli_kategori=False)
    assert cesitli["summary"]["categories"] >= cesitsiz["summary"]["categories"]
    assert cesitli["summary"]["categories"] >= 4


def test_haric_kategori_ve_basit_tarifler():
    for a in aday_tarifler(MODEL, SECIM):
        assert a["category"] != "İçecek" and len(a["malzemeler"]) >= 3   # "patates + yağ" gibi tarifler yok


def test_ayni_adli_tarifler_turkce_buyuk_harfle_de_elenir():
    """'IZGARA KÖFTE' ile 'ızgara köfte' aynı tariftir; lower() 'I'yı 'i' yaptığı için ayıramazdı."""
    class SahteModel:
        kategori_knn = {}

        def oner(self, malzemeler, k, kategori=""):
            tarif = {"category": "Ana Yemek", "matched": ["kıyma", "soğan"], "missing": ["ekmek"],
                     "basic": ["tuz"], "similarity": 0.9}
            return [dict(tarif, id=1, name="IZGARA KÖFTE"), dict(tarif, id=2, name="ızgara köfte")]

    assert [a["id"] for a in aday_tarifler(SahteModel(), ["kıyma"])] == [1]


def test_maliyet_fonksiyonu():
    aday = {"malzemeler": {"un", "süt", "krema"}, "category": "Tatlı"}
    assert maliyet(aday, set(), set(), {}) == 3                    # hepsi alınacak
    assert maliyet(aday, {"un"}, set(), {}) == 2 - 0.5             # biri evde
    assert maliyet(aday, set(), {"krema"}, {}) == 2 - 0.25         # biri önceden alınmış
    assert maliyet(aday, set(), set(), {"Tatlı": 2}) == 3 + 2 * 1.5   # aynı kategori iki kez seçilmiş
    assert maliyet(aday, set(), set(), {"Tatlı": 2}, farkli_kategori=False) == 3


def test_gun_sayisi_ve_sinirlar():
    assert len(haftalik_menu(MODEL, SECIM, gun_sayisi=3)["days"]) == 3
    assert gun_adi(8) == "2. hafta Pazartesi"
    bos = haftalik_menu(MODEL, ["uzay tozu"])
    assert bos == {"days": [], "shopping_list": [], "summary": None}


def test_ayni_girdi_ayni_menu():
    assert haftalik_menu(MODEL, SECIM) == MENU


def test_yardimci_sayim():
    tarifler = [{"malzemeler": {"un", "süt"}}, {"malzemeler": {"süt", "krema"}}]
    assert alinacak_malzeme_sayisi(tarifler, {"un"}) == 2


if __name__ == "__main__":
    testler = [f for ad, f in sorted(globals().items()) if ad.startswith("test_")]
    for t in testler:
        with contextlib.redirect_stdout(io.StringIO()):
            t()
        print(f"  ✔ {t.__name__}")
    print(f"Tüm testler geçti ✔ ({len(testler)} test)")
