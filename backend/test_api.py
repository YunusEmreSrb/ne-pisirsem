"""
Backend API'sini örnek isteklerle test eder (Flask test istemcisi, sunucu açmaya gerek yok).
Sorumlu: Mustafa Mert Doğan
Çalıştırma (proje kökünden): python backend/test_api.py
"""

import contextlib
import io
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db
from app import app

# Testler indirilen büyük veriye değil, her zaman küçük örnek veriye dayanır.
from preprocessing.clean_data import ORNEK_VERI, temizle

gecen = 0


def kontrol(aciklama, kosul):
    global gecen
    assert kosul, f"HATA: {aciklama}"
    gecen += 1
    print(f"  ✔ {aciklama}")


def main():
    klasor = tempfile.mkdtemp()
    try:
        testler(klasor)
    finally:
        shutil.rmtree(klasor, ignore_errors=True)


def testler(klasor):
    gecici = os.path.join(klasor, "test.db")
    csv = os.path.join(klasor, "ornek_temiz.csv")
    with contextlib.redirect_stdout(io.StringIO()):
        temizle(ORNEK_VERI, csv)
    # Gerçek veritabanı ve model dosyalarına dokunmamak için geçici yollar
    app.config.update(DB_YOLU=gecici, CSV_YOLU=csv, MODEL_YOLU=os.path.join(klasor, "model.joblib"))
    db.veritabanini_hazirla(gecici, csv)
    c = app.test_client()

    print("Tarif listeleme")
    r = c.get("/api/recipes")
    kontrol("200 döner ve liste dolu", r.status_code == 200 and r.json["total"] > 0)
    kontrol("varsayılan limit 20", r.json["count"] == min(20, r.json["total"]))
    kontrol("her tarifte is_favorite alanı var", all("is_favorite" in t for t in r.json["recipes"]))

    print("Sayfalama")
    s1 = c.get("/api/recipes?limit=5&offset=0").json["recipes"]
    s2 = c.get("/api/recipes?limit=5&offset=5").json["recipes"]
    kontrol("sayfalar farklı tarifler döndürür", {t["id"] for t in s1}.isdisjoint({t["id"] for t in s2}))
    kontrol("limit en fazla 100", c.get("/api/recipes?limit=5000").json["count"] <= 100)
    kontrol("hatalı limit 400", c.get("/api/recipes?limit=abc").status_code == 400)
    kontrol("ondalık limit 400", c.get("/api/recipes?limit=2.5").status_code == 400)
    kontrol("çok büyük offset sınıra çekilir", c.get("/api/recipes?offset=" + "9" * 30).status_code == 200)

    print("Arama (Türkçe harf duyarlı)")
    r = c.get("/api/recipes?q=çorba")
    kontrol("küçük harfle 'çorba' → 'Çorbası' bulunur", r.json["total"] > 0
            and all("Çorba" in t["name"] for t in r.json["recipes"]))
    kontrol("'izmir' ve 'İZMİR' aramaları 'İzmir Köfte'yi bulur",
            c.get("/api/recipes?q=izmir").json["total"] == 1 and c.get("/api/recipes?q=İZMİR").json["total"] == 1)
    kontrol("olmayan yemek → boş liste", c.get("/api/recipes?q=xyzxyz").json["total"] == 0)

    print("Kategori filtresi")
    r = c.get("/api/recipes?category=Tatlı&limit=100")
    kontrol("hepsi Tatlı", r.json["total"] > 0 and all(t["category"] == "Tatlı" for t in r.json["recipes"]))
    r = c.get("/api/recipes?q=çorba&category=Ana Yemek")
    kontrol("arama + filtre birlikte çalışır", r.json["total"] == 0)

    print("Detay, kategoriler, malzemeler, istatistik")
    kontrol("detay döner", c.get("/api/recipes/1").json["id"] == 1)
    kontrol("olmayan tarif 404 (JSON)", c.get("/api/recipes/99999").status_code == 404
            and "error" in c.get("/api/recipes/99999").json)
    kontrol("SQLite sınırını aşan id 404", c.get("/api/recipes/99999999999999999999").status_code == 404
            and c.get("/tarif/99999999999999999999").status_code == 404)
    kontrol("kategoriler gelir", "Çorba" in c.get("/api/categories").json)
    malz = c.get("/api/ingredients?counts=1").json
    kontrol("malzemeler sıklığa göre sıralı gelir", malz[0]["count"] >= malz[-1]["count"] and malz[0]["name"] == "tuz")
    kontrol("malzeme araması ve limit", set(c.get("/api/ingredients?q=biber").json) == {"biber", "karabiber", "pul biber", "biber salçası"}
            and len(c.get("/api/ingredients?limit=5").json) == 5)
    st = c.get("/api/stats").json
    kontrol("istatistik tutarlı", st["recipe_count"] == sum(st["categories"].values()))
    kontrol("olmayan API yolu JSON 404", c.get("/api/yok").status_code == 404 and "error" in c.get("/api/yok").json)

    print("Öneri (KNN)")
    r = c.post("/api/recommend", json={"ingredients": ["yumurta", "domates", "biber"], "k": 3})
    kontrol("öneri döner", r.status_code == 200 and r.json["count"] > 0)
    kontrol("ilk öneri Menemen", r.json["recommendations"][0]["name"] == "Menemen")
    kontrol("eksik malzeme, temel malzeme ve favori alanı var",
            {"missing", "matched", "basic", "is_favorite"} <= set(r.json["recommendations"][0])
            and "tuz" in r.json["recommendations"][0]["basic"])
    r = c.post("/api/recommend", json={"ingredients": ["yumurta", "süt", "un"], "category": "Tatlı"})
    kontrol("kategoriye göre öneri", all(o["category"] == "Tatlı" for o in r.json["recommendations"]))
    kontrol("boş liste 400", c.post("/api/recommend", json={"ingredients": []}).status_code == 400)
    kontrol("liste olmayan girdi 400", c.post("/api/recommend", json={"ingredients": "yumurta"}).status_code == 400)
    kontrol("JSON olmayan gövde 400", c.post("/api/recommend", data="abc").status_code == 400)
    kontrol("nesne olmayan JSON gövde 400", c.post("/api/recommend", json=["yumurta"]).status_code == 400)
    kontrol("k ondalık / true / metin → 400", all(
        c.post("/api/recommend", json={"ingredients": ["yumurta"], "k": k}).status_code == 400 for k in (1.9, True, "5")))
    for sonsuz in ("Infinity", "1e400"):
        r = c.post("/api/recommend", data='{"ingredients": ["yumurta"], "k": %s}' % sonsuz, content_type="application/json")
        kontrol(f"k = {sonsuz} → 400 JSON", r.status_code == 400 and "error" in r.json)
    kontrol("çok büyük k sınıra çekilir", c.post("/api/recommend", json={"ingredients": ["yumurta"], "k": 10**30}).status_code == 200)
    kontrol("çok uzun malzeme adı 400", c.post("/api/recommend", json={"ingredients": ["a" * 101]}).status_code == 400)
    r = c.post("/api/recommend", data='{"ingredients": ["' + "a" * 70000 + '"]}', content_type="application/json")
    kontrol("64 KB'tan büyük gövde 413 (JSON)", r.status_code == 413 and "error" in r.json)

    print("Benzer tarifler (KNN)")
    mercimek = c.get("/api/recipes?q=Mercimek Çorbası").json["recipes"][0]["id"]
    r = c.get(f"/api/recipes/{mercimek}/similar?k=4")
    kontrol("benzer tarifler döner", r.status_code == 200 and len(r.json["similar"]) == 4)
    kontrol("tarifin kendisi benzerlerde yok", all(b["id"] != mercimek for b in r.json["similar"]))
    kontrol("benzerlerde favori alanı var", all("is_favorite" in b for b in r.json["similar"]))
    kontrol("olmayan tarifin benzerleri 404", c.get("/api/recipes/99999/similar").status_code == 404
            and c.get("/api/recipes/99999999999999999999/similar").status_code == 404)

    print("Bir malzeme daha")
    r = c.post("/api/next-ingredient", json={"ingredients": ["süt", "şeker", "pirinç"], "k": 3})
    kontrol("öneri döner", r.status_code == 200 and r.json["suggestions"][0]["ingredient"] == "tereyağı")
    kontrol("alanlar tam", {"ingredient", "complete", "almost", "examples"} <= set(r.json["suggestions"][0])
            and "makeable_now" in r.json)
    kontrol("hatalı girdi 400", c.post("/api/next-ingredient", json={"ingredients": []}).status_code == 400)
    kontrol("k sonsuz → 400", c.post("/api/next-ingredient", data='{"ingredients": ["süt"], "k": 1e400}',
                                     content_type="application/json").status_code == 400)

    print("Yapılabilir tarifler ve daha fazla öneri")
    secim = ["patates", "sıvı yağ", "yumurta", "süt", "un", "şeker"]
    toplam = c.post("/api/next-ingredient", json={"ingredients": secim}).json["makeable_now"]
    r = c.post("/api/makeable", json={"ingredients": secim, "limit": 2})
    kontrol("yapılabilir sayısı 'bir malzeme daha' ile aynı", r.status_code == 200 and r.json["total"] == toplam > 0)
    kontrol("limit uygulanır", len(r.json["recipes"]) == min(2, toplam))
    r2 = c.post("/api/makeable", json={"ingredients": secim, "limit": 2, "offset": 2}).json["recipes"]
    kontrol("sayfalar çakışmaz", {t["id"] for t in r.json["recipes"]}.isdisjoint({t["id"] for t in r2}))
    kontrol("hatalı girdi 400", c.post("/api/makeable", json={"ingredients": "x"}).status_code == 400)
    kontrol("50'den fazla malzeme 400", c.post("/api/makeable", json={"ingredients": ["m"] * 51}).status_code == 400)
    kontrol("limit/offset ondalık, true ya da sonsuz → 400", all(
        c.post("/api/makeable", data='{"ingredients": ["süt"], ' + alan + '}', content_type="application/json").status_code == 400
        for alan in ('"limit": 2.5', '"offset": true', '"offset": 1e400', '"limit": -Infinity')))
    kontrol("çok büyük offset boş sayfa döner", c.post("/api/makeable", json={"ingredients": secim, "offset": 10**30}).json["recipes"] == [])
    r = c.post("/api/recommend", json={"ingredients": ["un", "şeker", "yumurta", "süt", "tereyağı"], "k": 30})
    kontrol("20'den fazla öneri istenebilir", r.json["count"] > 20)

    print("Model–veritabanı uyumu")
    import app as uygulama
    kontrol("aynı veriden oluşan model ve veritabanı uyumlu", uygulama.model_veritabani_uyumu(uygulama.get_model()))
    from ml.recommender import TarifOnerici
    import pandas as pd
    baska = pd.read_csv(csv).head(10).assign(id=lambda d: d["id"] + 1000)
    with contextlib.redirect_stdout(io.StringIO()):
        kontrol("farklı veriden oluşan model uyumsuz bulunur",
                not uygulama.model_veritabani_uyumu(TarifOnerici().egit(baska)))

    print("Kategori kaynağı ve eski veritabanı")
    kontrol("tariflerde category_source alanı var", "category_source" in c.get("/api/recipes/1").json)
    kontrol("istatistikte model_categorized var", "model_categorized" in c.get("/api/stats").json)
    eski = os.path.join(klasor, "eski.db")
    import sqlite3
    conn = sqlite3.connect(eski)
    conn.executescript("""CREATE TABLE recipes (id INTEGER PRIMARY KEY, name TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'Diğer', ingredients TEXT NOT NULL, ingredients_clean TEXT NOT NULL,
        instructions TEXT NOT NULL);""")
    conn.close()
    with contextlib.closing(db.baglanti_al(eski)) as conn:       # açık bağlantı geçici klasörün silinmesini engeller
        db.tablolari_olustur(conn)
    with contextlib.closing(sqlite3.connect(eski)) as conn:
        sutunlar = {r[1] for r in conn.execute("PRAGMA table_info(recipes)")}
    kontrol("eski veritabanına yeni sütun eklenir", "category_source" in sutunlar)

    print("Favoriler")
    kontrol("favori eklenir (201)", c.post("/api/favorites", json={"recipe_id": 1}).status_code == 201)
    kontrol("tekrar eklemek 200 döner, çoğalmaz", c.post("/api/favorites", json={"recipe_id": 1}).status_code == 200
            and len(c.get("/api/favorites").json) == 1)
    kontrol("detayda is_favorite=True", c.get("/api/recipes/1").json["is_favorite"] is True)
    kontrol("olmayan tarif favoriye eklenemez", c.post("/api/favorites", json={"recipe_id": 99999}).status_code == 404)
    kontrol("hatalı recipe_id 400", c.post("/api/favorites", json={"recipe_id": "abc"}).status_code == 400)
    kontrol("ondalık / true recipe_id 400", all(
        c.post("/api/favorites", json={"recipe_id": i}).status_code == 400 for i in (1.9, True)))
    kontrol("SQLite sınırını aşan recipe_id 404", c.post("/api/favorites", json={"recipe_id": 2**64}).status_code == 404)
    kontrol("SQLite sınırını aşan favori silme 404", c.delete("/api/favorites/99999999999999999999").status_code == 404)
    kontrol("favori silinir", c.delete("/api/favorites/1").status_code == 200)
    kontrol("olmayan favori 404", c.delete("/api/favorites/1").status_code == 404)

    print("Sayfalar")
    for yol in ["/", "/malzemeler", "/favoriler", "/tarif/1"]:
        kontrol(f"{yol} açılır", c.get(yol).status_code == 200)
    kontrol("olmayan tarif sayfası 404", c.get("/tarif/99999").status_code == 404)

    print(f"\nTüm testler geçti ✔ ({gecen} kontrol)")


if __name__ == "__main__":
    main()
