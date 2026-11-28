"""
Backend API'sini örnek isteklerle test eder (Flask test istemcisi, sunucu açmaya gerek yok).
Sorumlu: Mustafa Mert Doğan
Çalıştırma (proje kökünden): python backend/test_api.py
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db
from app import app

gecen = 0


def kontrol(aciklama, kosul):
    global gecen
    assert kosul, f"HATA: {aciklama}"
    gecen += 1
    print(f"  ✔ {aciklama}")


def main():
    gecici = tempfile.NamedTemporaryFile(suffix=".db", delete=False).name
    app.config["DB_YOLU"] = gecici
    db.veritabanini_hazirla(gecici)
    c = app.test_client()

    print("GET /api/recipes")
    r = c.get("/api/recipes")
    kontrol("200 döner", r.status_code == 200)
    kontrol("tarif listesi dolu", r.json["total"] > 0 and len(r.json["recipes"]) > 0)

    print("GET /api/recipes?q=çorba (arama)")
    r = c.get("/api/recipes?q=Çorba")
    kontrol("sadece adında 'Çorba' geçenler", all("Çorba" in t["name"] for t in r.json["recipes"]))

    print("GET /api/recipes?category=Tatlı (filtre)")
    r = c.get("/api/recipes?category=Tatlı")
    kontrol("hepsi Tatlı kategorisinde", r.json["total"] > 0 and all(t["category"] == "Tatlı" for t in r.json["recipes"]))

    print("GET /api/recipes?limit=abc (hatalı istek)")
    kontrol("400 döner", c.get("/api/recipes?limit=abc").status_code == 400)

    print("GET /api/recipes/1 ve /api/recipes/99999")
    kontrol("detay döner", c.get("/api/recipes/1").json["id"] == 1)
    kontrol("olmayan tarif 404", c.get("/api/recipes/99999").status_code == 404)

    print("GET /api/categories, /api/ingredients")
    kontrol("kategoriler gelir", "Çorba" in c.get("/api/categories").json)
    kontrol("malzemeler gelir", "yumurta" in c.get("/api/ingredients").json)

    print("POST /api/recommend")
    r = c.post("/api/recommend", json={"ingredients": ["yumurta", "domates", "biber"], "k": 3})
    kontrol("öneri döner", r.status_code == 200 and r.json["count"] > 0)
    kontrol("ilk öneri Menemen", r.json["recommendations"][0]["name"] == "Menemen")
    kontrol("eksik malzeme alanı var", "missing" in r.json["recommendations"][0])
    kontrol("boş liste 400", c.post("/api/recommend", json={"ingredients": []}).status_code == 400)

    print("Favoriler")
    kontrol("favori eklenir", c.post("/api/favorites", json={"recipe_id": 1}).status_code == 201)
    kontrol("favori listelenir", any(f["id"] == 1 for f in c.get("/api/favorites").json))
    kontrol("favori silinir", c.delete("/api/favorites/1").status_code == 200)
    kontrol("olmayan favori 404", c.delete("/api/favorites/1").status_code == 404)

    os.remove(gecici)
    print(f"\nTüm testler geçti ✔ ({gecen} kontrol)")


if __name__ == "__main__":
    main()
