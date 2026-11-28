"""
Ne Pişirsem? - Flask Backend
Sorumlu: Mustafa Mert Doğan

Çalıştırma (proje kök klasöründen):
    python backend/app.py
Tarayıcı: http://127.0.0.1:5000
"""

import os
import sys

from flask import Flask, g, jsonify, render_template, request

import db

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJE_KOKU)

app = Flask(
    __name__,
    template_folder=os.path.join(PROJE_KOKU, "frontend", "templates"),
    static_folder=os.path.join(PROJE_KOKU, "frontend", "static"),
)
app.json.ensure_ascii = False      # Türkçe karakterler JSON'da düzgün görünsün
app.config["DB_YOLU"] = db.DB_YOLU

_model = None


def get_db():
    if "db" not in g:
        g.db = db.baglanti_al(app.config["DB_YOLU"])
    return g.db


@app.teardown_appcontext
def close_db(_hata):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def get_model():
    """KNN modelini ilk istekte bir kez eğitir (Yunus Emre'nin ml/recommender.py modülü)."""
    global _model
    if _model is None:
        import pandas as pd
        from ml.recommender import TarifOnerici
        _model = TarifOnerici(n_komsu=15).egit(pd.read_csv(db.CSV_YOLU))
    return _model


def hata(mesaj, kod=400):
    return jsonify({"error": mesaj}), kod


# ------------------- Sayfalar -------------------

@app.route("/")
def ana_sayfa():
    return render_template("index.html")


@app.route("/malzemeler")
def malzeme_sayfasi():
    return render_template("ingredients.html")


# ------------------- API: Tarifler -------------------

@app.get("/api/recipes")
def api_tarifler():
    """Tarif listeleme + yemek adına göre arama + kategori filtreleme.
    Örnek: /api/recipes?q=çorba&category=Çorba&limit=10&offset=0"""
    try:
        limit = min(int(request.args.get("limit", 20)), 100)
        offset = max(int(request.args.get("offset", 0)), 0)
    except ValueError:
        return hata("limit ve offset sayı olmalıdır")
    toplam, tarifler = db.tarifleri_getir(
        get_db(),
        arama=request.args.get("q", "").strip(),
        kategori=request.args.get("category", "").strip(),
        limit=limit,
        offset=offset,
    )
    return jsonify({"total": toplam, "count": len(tarifler), "recipes": tarifler})


@app.get("/api/recipes/<int:tarif_id>")
def api_tarif_detay(tarif_id):
    tarif = db.tarif_getir(get_db(), tarif_id)
    return jsonify(tarif) if tarif else hata("Tarif bulunamadı", 404)


@app.get("/api/categories")
def api_kategoriler():
    return jsonify(db.kategorileri_getir(get_db()))


@app.get("/api/ingredients")
def api_malzemeler():
    return jsonify(db.malzemeleri_getir(get_db()))


# ------------------- API: Öneri (KNN) -------------------

@app.post("/api/recommend")
def api_oneri():
    """Gövde: {"ingredients": ["yumurta", "domates"], "k": 5}"""
    veri = request.get_json(silent=True) or {}
    malzemeler = veri.get("ingredients")
    if not isinstance(malzemeler, list) or not malzemeler:
        return hata("'ingredients' boş olmayan bir liste olmalıdır")
    k = max(1, min(int(veri.get("k", 5)), 20))
    sonuclar = get_model().oner(malzemeler, k=k)
    return jsonify({"selected": malzemeler, "count": len(sonuclar), "recommendations": sonuclar})


# ------------------- API: Favoriler -------------------

@app.get("/api/favorites")
def api_favoriler():
    return jsonify(db.favorileri_getir(get_db()))


@app.post("/api/favorites")
def api_favori_ekle():
    veri = request.get_json(silent=True) or {}
    tarif_id = veri.get("recipe_id")
    if not isinstance(tarif_id, int) or db.tarif_getir(get_db(), tarif_id) is None:
        return hata("Geçerli bir 'recipe_id' gönderilmelidir")
    db.favori_ekle(get_db(), tarif_id)
    return jsonify({"message": "Favorilere eklendi", "recipe_id": tarif_id}), 201


@app.delete("/api/favorites/<int:tarif_id>")
def api_favori_sil(tarif_id):
    if not db.favori_sil(get_db(), tarif_id):
        return hata("Favori bulunamadı", 404)
    return jsonify({"message": "Favorilerden çıkarıldı", "recipe_id": tarif_id})


if __name__ == "__main__":
    db.veritabanini_hazirla(app.config["DB_YOLU"])
    app.run(debug=True)
