"""Ön işleme ve SQLite aktarımı için testler. Çalıştırma: python preprocessing/test_clean_data.py
Sorumlu: Kasım Can Yıldırım

Testler indirilen büyük veri setine değil, her zaman data/raw/sample_recipes.csv örnek verisine
ve gerçek veri setinin şemasını taklit eden küçük tablolara dayanır."""
import os
import shutil
import sqlite3
import sys
import tempfile
from collections import Counter

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean_data import (ORNEK_VERI, adimlari_duzenle, bosluklari_birlestir, eksikleri_temizle, ekleri_birlestir,
                        geri_cekilme_haritasi, html_duzelt, kategori_duzenle, kategori_tahmin_et, malzeme_adini_temizle,
                        malzeme_listesi_cikar, malzemeleri_standartlastir, sutunlari_duzenle,
                        temizle, turkce_kucuk_harf, yinelenenleri_temizle)
from import_to_sqlite import aktar, dogrula


def test_turkce_kucuk_harf():
    assert turkce_kucuk_harf("IŞIK İNCİR") == "ışık incir"


def test_malzeme_adi():
    assert malzeme_adini_temizle("2 adet Kuru Soğan") == "soğan"
    assert malzeme_adini_temizle("1 su bardağı kırmızı mercimek") == "kırmızı mercimek"
    assert malzeme_adini_temizle("1 yemek kaşığı domates salçası") == "domates salçası"
    assert malzeme_adini_temizle("1 yemek kaşığı biber salçası") == "biber salçası"
    assert malzeme_adini_temizle("1 yemek kaşığı salça") == "domates salçası"
    assert malzeme_adini_temizle("1 tatlı kaşığı acı biber salçası") == "biber salçası"
    assert malzeme_adini_temizle("1 kaşık ev salçası") == "domates salçası"
    assert malzeme_adini_temizle("2 adet salçalık biber") == "salçalık biber"
    assert malzeme_adini_temizle("125 gram margarin") == "margarin"
    assert malzeme_adini_temizle("3 adet domatesi") == "domates"
    assert malzeme_adini_temizle("1 yemek kaşığı sıvıyağ") == "sıvı yağ"
    assert malzeme_adini_temizle("1 su bardağı pudra şekeri") == "pudra şekeri"   # ayrı ürün
    assert malzeme_adini_temizle("2 su bardağı toz şeker") == "şeker"
    assert malzeme_adini_temizle("Yarım su bardağı pudra şeker") == "pudra şekeri"


def test_ondalik_virgul_ve_ekli_olculer():
    # Islak Sandviç Kurabiye: un satırı ondalık virgülden bölünüp tamamen kayboluyordu
    satir = ("3 ,5 su bardağından biraz fazla un( Siz gene de dikkatli ekleyin hamur toparlandı mı "
             "fazla un eklemeye gerek yok)")
    assert malzeme_listesi_cikar([satir]) == ["un"]
    assert malzeme_listesi_cikar(satir) == ["un"]                 # metin girdisi de bölünmez
    assert malzeme_listesi_cikar(["1 su bardağı pudra şekeri"]) == ["pudra şekeri"]
    assert malzeme_listesi_cikar(["2 su bardağı toz şeker"]) == ["şeker"]
    for yazim in ["3,5 su bardağı un", "3 ,5 su bardağı un", "3, 5 su bardağı un"]:
        assert malzeme_listesi_cikar([yazim]) == ["un"], yazim
        assert malzeme_listesi_cikar(yazim) == ["un"], yazim
    assert malzeme_listesi_cikar("2,5 su bardağı un, 1 yumurta") == ["un", "yumurta"]
    assert malzeme_listesi_cikar(["tuz , karabiber"]) == ["tuz", "karabiber"]
    assert malzeme_adini_temizle("1 su bardağından 2 parmak eksik sıvı yağ") == "sıvı yağ"
    assert malzeme_adini_temizle("Yarım çay kaşığının ucuyla tuz") == "tuz"
    assert malzeme_adini_temizle("1 Türk kahvesi fincanı süt") == "süt"
    assert malzeme_adini_temizle("1 paketinden biraz az kabartma tozu") == "kabartma tozu"
    assert malzeme_adini_temizle("Aldığı kadar un (ölçü vermedim") == "un"   # kapanmamış parantez
    assert malzeme_adini_temizle("3 veya 4 su bardağı un") == "un"            # sayı alternatifi
    assert malzeme_adini_temizle("1 / 2 su bardağı un") == "un"
    assert malzeme_adini_temizle("Aldığı\xa0 kadar elenmiş un") == "un"
    assert malzeme_listesi_cikar(["1 su bardağı toz şeker+1 yemek kaşığı pudra şekeri"]) == [
        "şeker", "pudra şekeri"]


def test_su_bardagi_yazim_hatasi():
    # Veri setinde ~235 tarifte "su bardağı" yerine "şu bardağı" yazılmış
    assert malzeme_adini_temizle("1 şu bardağı mercimek") == "mercimek"
    assert malzeme_adini_temizle("2 Şu Bardağı un") == "un"
    assert malzeme_listesi_cikar("1 şu bardağı süt\n1 şu bardağı su") == ["süt", "su"]
    assert malzeme_adini_temizle("2 yemek kaşığı şu") == "su"


def test_html_varlik_kalintilari():
    assert html_duzelt("Kurabiye By P & amp ; amp ;Back") == "Kurabiye By P &Back"
    assert html_duzelt("Tuz &amp; Karabiber") == "Tuz & Karabiber"
    assert html_duzelt("Tavuk & Pilav") == "Tavuk & Pilav"
    assert html_duzelt("Ayvalı &Amp; Elmalı") == "Ayvalı & Elmalı"
    df = pd.DataFrame({"name": ["Kek &amp;amp; Çay"], "category": ["Tatlı"],
                       "ingredients": ["un"], "instructions": ["karıştır"]})
    assert eksikleri_temizle(df)["name"].iloc[0] == "Kek & Çay"


def test_veri_setindeki_zor_yazimlar():
    # Turkish Recipe Corpus'ta görülen yazım biçimleri
    assert malzeme_adini_temizle("1, 5 – 2 Tatlı kaşığı tuz") == "tuz"
    assert malzeme_adini_temizle("3 büyük boy patates") == "patates"
    assert malzeme_adini_temizle("İnce kıyılmış maydanoz avuç içi kadar") == "maydanoz"
    assert malzeme_adini_temizle("Galeta unu veya ekmek içi (hamur yumuşak olursa)") == "galeta unu"
    assert malzeme_adini_temizle("1/2 çay bardağı zeytinyağı") == "zeytinyağı"
    assert malzeme_adini_temizle("Kızartmak için sıvı yağ") == "sıvı yağ"
    assert malzeme_adini_temizle("Hamuru için: 3 su bardağı un") == "un"
    assert malzeme_adini_temizle("1 kg tavuk kuşbaşı") == "tavuk"
    assert malzeme_adini_temizle("Bütün ölçüler sizin yaprağınıza göre değişir") == ""   # not, malzeme değil


def test_malzeme_listesi():
    assert malzeme_listesi_cikar("2 adet yumurta, 1 adet soğan, 3 adet yumurta") == ["yumurta", "soğan"]
    assert malzeme_listesi_cikar(None) == []
    assert malzeme_listesi_cikar(["Tuz, karabiber, pul biber"]) == ["tuz", "karabiber", "pul biber"]
    assert malzeme_listesi_cikar(["tuz ve karabiber"]) == ["tuz", "karabiber"]


def test_ekli_yazimlar_koke_cevrilir():
    listeler = pd.Series([["patates", "un"], ["patates"], ["patatesleri", "un"]])
    assert list(ekleri_birlestir(listeler)) == [["patates", "un"], ["patates"], ["patates", "un"]]


def test_yalniz_boslukla_ayrilan_yazimlar_birlesir():
    listeler = pd.Series([["pul biber", "dereotu"], ["pul biber"], ["pulbiber", "dere otu", "tuz"]])
    assert list(bosluklari_birlestir(listeler)) == [["pul biber", "dereotu"], ["pul biber"],
                                                    ["pul biber", "dereotu", "tuz"]]
    assert malzeme_adini_temizle("100 gr Tereyağ") == "tereyağı"


def test_adimlar():
    adimlar = ["1. Patatesleri doğrayalım.", "Yağda kızartalım.",
               "2. Kahvaltıya Çıtır Patates 12.03.2019 14:22 tarihinde güncellendi."]
    assert adimlari_duzenle(adimlar) == "Patatesleri doğrayalım.\nYağda kızartalım."


def test_kategoriler():
    assert kategori_duzenle("tatlı & pasta", "Revani") == "Tatlı"
    assert kategori_duzenle("tavuk & kümes", "Tavuk Sote") == "Tavuk Yemekleri"
    assert kategori_duzenle("diğer", "Sebzeli Bulgur Çorbası") == "Çorba"     # "diğer" → tahmin
    assert kategori_tahmin_et("Kakaolu Puding") == "Tatlı"
    assert kategori_tahmin_et("Ispanaklı Börek") == "Hamur İşi"
    assert kategori_tahmin_et("Kekikli Tavuk") == "Tavuk Yemekleri"         # "kek" ≠ "kekik"
    assert kategori_tahmin_et("Bilinmeyen Yemek") == "Diğer"


def test_gercek_veri_seti_semasi():
    """Ethosoft/Turkish-Recipe-Corpus 'structured' şemasıyla aynı sütunlar."""
    ham = pd.DataFrame({
        "recipe_name": ["Kahvaltıya Çıtır Patates", "Fırın Sütlaç", "Fırın Sütlaç"],
        "ingredients": [["2 patates", "1 yemek kaşığı mısır unu", "Tuz"],
                        ["1 litre süt", "1 su bardağı şeker", "Yarım su bardağı pirinç"],
                        ["1 litre süt", "1 su bardağı şeker", "Yarım su bardağı pirinç"]],
        "steps": [["Patatesleri doğrayalım.", "2. Mısır ununa bulayıp kızartalım.",
                   "3. Kahvaltıya Çıtır Patates 01.02.2020 10:00 tarihinde güncellendi."],
                  ["1. Pirinci haşlayın.", "2. Süt ve şekeri ekleyip fırınlayın."],
                  ["1. Pirinci haşlayın.", "2. Süt ve şekeri ekleyip fırınlayın."]],
        "category": ["diğer", "tatlı & pasta", "tatlı & pasta"],
        "ingredient_count": [3, 3, 3], "step_count": [3, 2, 2],
        "raw_ingredients": ["…", "…", "…"], "raw_steps": ["…", "…", "…"],
    })
    df = sutunlari_duzenle(ham)
    assert list(df.columns) == ["name", "category", "ingredients", "instructions"]
    assert df["ingredients"].iloc[0] == "2 patates\n1 yemek kaşığı mısır unu\nTuz"
    assert "güncellendi" not in df["instructions"].iloc[0]
    df = yinelenenleri_temizle(eksikleri_temizle(df))
    assert len(df) == 2
    assert list(df["category"]) == ["Kahvaltılık", "Tatlı"]
    df = malzemeleri_standartlastir(df)
    assert df["ingredients_clean"].iloc[0] == "patates|mısır unu|tuz"
    assert df["ingredients_clean"].iloc[1] == "süt|şeker|pirinç"


def test_temizleme_adimlari():
    ham = pd.DataFrame({
        "title": ["Menemen", "Menemen", "", "Tek Malzemeli", "Kek"],
        "kategori": ["Kahvaltılık", "Kahvaltılık", "Tatlı", "Tatlı", None],
        "ingredients": ["2 yumurta, 1 domates", "2 yumurta, 1 domates", "un, şeker", "şeker", "un, şeker, yumurta"],
        "instructions": ["Pişirin.", "Pişirin.", "Karıştırın.", "Karıştırın.", "Fırınlayın."],
        "url": ["a", "b", "c", "d", "e"],
    })
    df = sutunlari_duzenle(ham)
    assert "url" not in df.columns
    df = eksikleri_temizle(df)
    assert len(df) == 4                                   # adı boş olan silindi
    assert df[df["name"] == "Kek"]["category"].iloc[0] == "Tatlı"   # kategori tahmin edildi
    df = yinelenenleri_temizle(df)
    assert len(df) == 3                                   # tekrar eden Menemen silindi
    df = malzemeleri_standartlastir(df)
    assert len(df) == 2                                   # tek malzemeli tarif silindi


def test_nadir_malzemeler_modelden_cikarilir():
    df = pd.DataFrame({"name": ["a", "b", "c"], "category": ["x"] * 3,
                       "ingredients": ["un\nşeker\nsafran", "un\nşeker", "un\nşeker"],
                       "instructions": ["…"] * 3})
    sonuc = malzemeleri_standartlastir(df, min_frekans=2)
    assert "safran" not in "|".join(sonuc["ingredients_clean"])


def test_nadir_ad_sondaki_kelimelere_geri_cekilir():
    df = pd.DataFrame({"name": ["a", "b", "c"], "category": ["x"] * 3,
                       "ingredients": ["2. 5 su bardağı doğal kesme makarna\nsarımsak\nmakarna",
                                       "makarna\nsarımsak", "makarna\nsarımsak"],
                       "instructions": ["…"] * 3})
    sonuc = malzemeleri_standartlastir(df, min_frekans=2)
    assert sonuc["ingredient_list"].iloc[0] == ["makarna", "sarımsak"]   # tekrar tekillendi


def test_geri_cekilme_ara_ad_ve_yasak_hedef():
    sayac = Counter({"doğal kesme makarna": 1, "kesme makarna": 40, "makarna": 900,
                     "maydanozun sapı": 1, "sapı": 50, "nadir ürün": 1})
    harita = geri_cekilme_haritasi(sayac, min_frekans=3, hedef_esik=30)
    assert harita == {"doğal kesme makarna": "kesme makarna"}   # 'sapı' yasak, 'ürün' yok
    assert malzeme_adini_temizle("bi miktar kimyon") == "kimyon"


def test_ornek_veri_ve_sqlite_aktarimi():
    gecici = tempfile.mkdtemp()
    csv, db = os.path.join(gecici, "temiz.csv"), os.path.join(gecici, "test.db")
    df = temizle(ORNEK_VERI, csv)
    assert len(df) > 40 and df["ingredients_clean"].str.len().gt(0).all()
    n = aktar(csv, db)
    assert n == len(df)
    assert dogrula(csv, db) == []
    aktar(csv, db)                                        # ikinci kez aktarınca kayıt çoğalmamalı
    conn = sqlite3.connect(db)
    assert conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0] == n
    conn.close()
    shutil.rmtree(gecici)


if __name__ == "__main__":
    import contextlib
    import io
    testler = [f for ad, f in sorted(globals().items()) if ad.startswith("test_")]
    for t in testler:
        with contextlib.redirect_stdout(io.StringIO()):   # adımların ara çıktılarını gizle
            t()
        print(f"  ✔ {t.__name__}")
    print(f"Tüm testler geçti ✔ ({len(testler)} test)")
