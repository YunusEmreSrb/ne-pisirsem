"""
Haftalık menü API testleri (Flask test istemcisi). Çalıştırma: python backend/test_menu.py
Sorumlu: Tarık Okur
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
    csv = os.path.join(klasor, "ornek.csv")
    with contextlib.redirect_stdout(io.StringIO()):
        temizle(ORNEK_VERI, csv)
    app.config.update(DB_YOLU=os.path.join(klasor, "t.db"), CSV_YOLU=csv,
                      MODEL_YOLU=os.path.join(klasor, "m.joblib"))
    with contextlib.redirect_stdout(io.StringIO()):
        db.veritabanini_hazirla(app.config["DB_YOLU"], csv)
    c = app.test_client()
    secim = ["yumurta", "domates", "peynir", "patates", "soğan", "un"]

    print("Sayfa")
    r = c.get("/menu")
    kontrol("/menu açılır", r.status_code == 200 and "Haftalık Menü" in r.get_data(as_text=True))
    kontrol("üst menüde bağlantı var", 'href="/menu"' in c.get("/").get_data(as_text=True))

    print("Menü planı")
    with contextlib.redirect_stdout(io.StringIO()):
        r = c.post("/api/menu-plan", json={"ingredients": secim})
    kontrol("200 döner, 7 gün", r.status_code == 200 and len(r.json["days"]) == 7)
    kontrol("gün alanları tam", {"day", "day_name", "recipe", "from_home", "reused", "to_buy", "basic"} <= set(r.json["days"][0]))
    kontrol("özet ve alışveriş listesi var", r.json["summary"]["new_ingredients"] == len(r.json["shopping_list"]))
    kontrol("tasarruf ≥ 0", r.json["summary"]["saved_ingredients"] >= 0)
    kontrol("tarifler veritabanındakiyle aynı", all(
        c.get(f"/api/recipes/{g['recipe']['id']}").json["name"] == g["recipe"]["name"] for g in r.json["days"]))
    kontrol("gün sayısı seçilebilir", len(c.post("/api/menu-plan", json={"ingredients": secim, "days": 3}).json["days"]) == 3)
    kontrol("çeşitlilik kapatılabilir", c.post("/api/menu-plan", json={"ingredients": secim, "diverse": False}).status_code == 200)

    print("Hatalı istekler")
    kontrol("boş malzeme 400", c.post("/api/menu-plan", json={"ingredients": []}).status_code == 400)
    kontrol("liste olmayan malzeme 400", c.post("/api/menu-plan", json={"ingredients": "yumurta"}).status_code == 400)
    kontrol("gün 0 → 400", c.post("/api/menu-plan", json={"ingredients": secim, "days": 0}).status_code == 400)
    kontrol("gün 15 → 400", c.post("/api/menu-plan", json={"ingredients": secim, "days": 15}).status_code == 400)
    kontrol("gün metin → 400", c.post("/api/menu-plan", json={"ingredients": secim, "days": "yedi"}).status_code == 400)
    kontrol("gün ondalık / true → 400", all(
        c.post("/api/menu-plan", json={"ingredients": secim, "days": d}).status_code == 400 for d in (7.9, True)))
    r = c.post("/api/menu-plan", data='{"ingredients": ["yumurta"], "days": 1e400}', content_type="application/json")
    kontrol("gün 1e400 (sonsuz) → 400 JSON", r.status_code == 400 and "error" in r.json)
    kontrol("50'den fazla malzeme 400", c.post("/api/menu-plan", json={"ingredients": ["m"] * 51}).status_code == 400)
    kontrol("diverse hatalı → 400", c.post("/api/menu-plan", json={"ingredients": secim, "diverse": "evet"}).status_code == 400)
    kontrol("bilinmeyen malzeme 422", c.post("/api/menu-plan", json={"ingredients": ["uzay tozu"]}).status_code == 422)

    print(f"\nTüm testler geçti ✔ ({gecen} kontrol)")


if __name__ == "__main__":
    main()
