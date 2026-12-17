"""
Uçtan uca test: ham veri → temizleme → SQLite → KNN modeli → Flask API → favoriler.
Sonuçları önceden bilinen örnek veriyle (data/raw/sample_recipes.csv) çalışır; indirilen
büyük veri setine ve gerçek veritabanı / model dosyalarına dokunmaz.
Ortak sorumluluk (tüm ekip). Çalıştırma (proje kökünden): python tests/test_uctan_uca.py
"""
import atexit
import os
import shutil
import subprocess
import sys
import tempfile

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "backend"))
sys.path.insert(0, KOK)


def calistir(*komut):
    sonuc = subprocess.run([sys.executable, *komut], cwd=KOK, capture_output=True, text=True,
                           encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert sonuc.returncode == 0, f"{' '.join(komut)} başarısız:\n{sonuc.stdout}\n{sonuc.stderr}"
    return sonuc.stdout


def main():
    gecici = tempfile.mkdtemp()
    atexit.register(shutil.rmtree, gecici, ignore_errors=True)   # Windows'ta açık kalan DB silmeyi engellemesin
    csv = os.path.join(gecici, "recipes_clean.csv")
    vt = os.path.join(gecici, "test.db")

    print("1) Veri temizleme (Kasım Can)")
    cikti = calistir("preprocessing/clean_data.py", "--input", "data/raw/sample_recipes.csv", "--output", csv)
    assert "Temiz veri kaydedildi" in cikti and os.path.exists(csv)
    print("   ✔ ham veri temizlendi")

    print("2) SQLite'a aktarım (Kasım Can)")
    cikti = calistir("preprocessing/import_to_sqlite.py", "--csv", csv, "--db", vt)
    assert "Aktarım kontrolü başarılı" in cikti
    print("   ✔ veritabanına aktarıldı ve doğrulandı")

    print("3) KNN modeli (Yunus Emre)")
    from ml.recommender import TarifOnerici
    import pandas as pd
    model = TarifOnerici().egit(pd.read_csv(csv))
    assert model.oner(["yumurta", "domates", "biber"])[0]["name"] == "Menemen"
    print("   ✔ model eğitildi ve doğru öneri verdi")

    print("4) Backend + kullanıcı senaryosu (Mustafa Mert + Tarık + Yunus)")
    import app as uygulama
    uygulama.app.config.update(DB_YOLU=vt, CSV_YOLU=csv, MODEL_YOLU=os.path.join(gecici, "model.joblib"))
    uygulama._model = model
    c = uygulama.app.test_client()

    for sayfa in ["/", "/malzemeler", "/favoriler"]:
        html = c.get(sayfa).get_data(as_text=True)
        assert "Ne Pişirsem?" in html and "api.js" in html, sayfa
    print("   ✔ sayfalar açılıyor")

    # Kullanıcı ana sayfada arar, kategoriye göre süzer
    ara = c.get("/api/recipes?q=menemen").json
    assert ara["total"] == 1
    assert all(t["category"] == "Çorba" for t in c.get("/api/recipes?category=Çorba").json["recipes"])
    print("   ✔ arama ve kategori filtresi")

    # Malzemelerini seçer, öneri alır
    oneriler = c.post("/api/recommend", json={"ingredients": ["yumurta", "domates", "biber"]}).json["recommendations"]
    ilk = oneriler[0]
    assert ilk["name"] == "Menemen" and ilk["missing"] == ["sıvı yağ"]
    print("   ✔ öneri ve eksik malzeme gösterimi")

    # "Bir malzeme daha alsan…" önerisine bakar ve benzer tarifleri görür
    ek = c.post("/api/next-ingredient", json={"ingredients": ["yumurta", "domates", "biber"]}).json
    assert ek["suggestions"] and ek["suggestions"][0]["ingredient"] == "sıvı yağ"     # → Menemen tamamlanır
    benzer = c.get(f"/api/recipes/{ilk['id']}/similar?k=3").json["similar"]
    assert len(benzer) == 3 and ilk["id"] not in [b["id"] for b in benzer]
    print("   ✔ bir malzeme daha önerisi ve benzer tarifler")

    # Kategori tahmin modeli: etiketsiz bir tarifin kategorisini tahmin eder
    from ml import category_model as km
    df = pd.read_csv(csv)
    etiketli = km.egitim_verisi(df)
    kat_model = km.boru_hatti(km.modeller()["Logistic Regression"]).fit(
        etiketli[["name", "ingredients_clean"]], etiketli["category"])
    tahmin = kat_model.predict(pd.DataFrame({"name": ["Tavuklu Sebze Çorbası"],
                                             "ingredients_clean": ["tavuk|havuç|şehriye|limon"]}))[0]
    assert tahmin == "Çorba", tahmin
    print("   ✔ kategori tahmin modeli")

    # Tarif detay sayfasını açar, favoriye ekler
    assert c.get(f"/tarif/{ilk['id']}").status_code == 200
    assert c.post("/api/favorites", json={"recipe_id": ilk["id"]}).status_code == 201
    assert [f["id"] for f in c.get("/api/favorites").json] == [ilk["id"]]
    tekrar = c.post("/api/recommend", json={"ingredients": ["yumurta", "domates", "biber"]}).json
    assert tekrar["recommendations"][0]["is_favorite"] is True
    print("   ✔ favoriye ekleme, listeleme ve önerilerde favori işareti")

    # Favoriden çıkarır
    assert c.delete(f"/api/favorites/{ilk['id']}").status_code == 200
    assert c.get("/api/favorites").json == []
    print("   ✔ favoriden çıkarma")

    print("\nUçtan uca test başarılı ✔")


if __name__ == "__main__":
    main()
