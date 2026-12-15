"""
Ne Pişirsem? - Flask Backend
Sorumlu: Mustafa Mert Doğan

Çalıştırma (proje kök klasöründen):
    python backend/app.py
Tarayıcı: http://127.0.0.1:5000
"""

import os
import sys
import threading

from flask import Flask, abort, g, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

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
app.config["CSV_YOLU"] = db.CSV_YOLU
app.config["MODEL_YOLU"] = os.path.join(PROJE_KOKU, "ml", "model", "knn_model.joblib")

_model = None
_model_kilit = threading.Lock()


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
    """Yunus Emre'nin KNN modelini bir kez yükler (kayıtlı model yoksa eğitip kaydeder)."""
    global _model
    with _model_kilit:
        if _model is None:
            from ml.recommender import modeli_getir
            _model = modeli_getir(app.config["CSV_YOLU"], app.config["MODEL_YOLU"])
            model_veritabani_uyumu(_model)
    return _model


def model_veritabani_uyumu(model) -> bool:
    """Model ile veritabanı aynı tarif verisinden mi oluşturulmuş? Değilse öneriler yanlış
    tarifleri açar (model başka id'ler kullanır). Bu durumda açık bir uyarı yazdırılır."""
    conn = db.baglanti_al(app.config["DB_YOLU"])
    try:
        db_sayisi = conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0]
        ornek = model.tarifler.sample(min(20, len(model.tarifler)), random_state=0)
        uyumsuz = sum(1 for i, ad in zip(ornek["id"], ornek["name"])
                      if (conn.execute("SELECT name FROM recipes WHERE id=?", (int(i),)).fetchone() or [None])[0] != ad)
    finally:
        conn.close()
    if db_sayisi != len(model.tarifler) or uyumsuz:
        print("\n" + "!" * 70 +
              f"\n UYARI: Model {len(model.tarifler)} tarifle, veritabanı {db_sayisi} tarifle oluşturulmuş."
              "\n Öneriler yanlış tarifleri açabilir. Düzeltmek için uygulamayı kapatıp sırayla:"
              "\n   python preprocessing/clean_data.py          (veri dosyasını yeniden üret)"
              "\n   python ml/category_model.py                 (kategorileri tahmin et)"
              "\n   python preprocessing/import_to_sqlite.py --reset"
              "\n   rm -f ml/model/knn_model.joblib"
              "\n" + "!" * 70 + "\n")
        return False
    return True


def hata(mesaj, kod=400):
    return jsonify({"error": mesaj}), kod


def sayi_al(ad, varsayilan, en_az, en_cok):
    deger = request.args.get(ad, varsayilan)
    try:
        return max(en_az, min(int(deger), en_cok))
    except (TypeError, ValueError):
        abort(400, description=f"'{ad}' bir sayı olmalıdır")


# ------------------- Hata yönetimi -------------------

@app.errorhandler(HTTPException)
def http_hatasi(e):
    if request.path.startswith("/api/"):
        return hata(e.description, e.code)
    if e.code == 404:
        try:
            return render_template("404.html"), 404
        except Exception:                  # şablon henüz yoksa düz metin döndür
            return "Sayfa bulunamadı", 404
    return e.description, e.code


@app.errorhandler(Exception)
def beklenmeyen_hata(e):
    app.logger.exception(e)
    if request.path.startswith("/api/"):
        return hata("Sunucuda beklenmeyen bir hata oluştu", 500)
    return "Sunucu hatası", 500


# ------------------- Sayfalar -------------------

@app.route("/")
def ana_sayfa():
    return render_template("index.html")


@app.route("/malzemeler")
def malzeme_sayfasi():
    return render_template("ingredients.html")


@app.route("/favoriler")
def favori_sayfasi():
    return render_template("favorites.html")


@app.route("/tarif/<int:tarif_id>")
def tarif_sayfasi(tarif_id):
    if db.tarif_getir(get_db(), tarif_id) is None:
        abort(404)
    return render_template("recipe.html", recipe_id=tarif_id)


# ------------------- API: Tarifler -------------------

@app.get("/api/recipes")
def api_tarifler():
    """Tarif listeleme + yemek adına göre arama + kategori filtreleme.
    Örnek: /api/recipes?q=çorba&category=Çorba&limit=10&offset=0"""
    limit = sayi_al("limit", 20, 1, 100)
    offset = sayi_al("offset", 0, 0, 10**9)
    toplam, tarifler = db.tarifleri_getir(
        get_db(),
        arama=request.args.get("q", "").strip(),
        kategori=request.args.get("category", "").strip(),
        limit=limit,
        offset=offset,
    )
    return jsonify({"total": toplam, "count": len(tarifler), "offset": offset, "recipes": tarifler})


@app.get("/api/recipes/<int:tarif_id>")
def api_tarif_detay(tarif_id):
    tarif = db.tarif_getir(get_db(), tarif_id)
    return jsonify(tarif) if tarif else hata("Tarif bulunamadı", 404)


@app.get("/api/categories")
def api_kategoriler():
    return jsonify(db.kategorileri_getir(get_db()))


@app.get("/api/ingredients")
def api_malzemeler():
    """Malzemeler, geçtikleri tarif sayısına göre sıralı.
    ?q=dom → adında 'dom' geçenler, ?limit=50 → ilk 50, ?counts=1 → tarif sayılarıyla birlikte"""
    malzemeler = db.malzemeleri_getir(get_db())
    q = db.tr_kucuk(request.args.get("q", "").strip())
    if q:
        malzemeler = [m for m in malzemeler if q in m["name"]]
    limit = sayi_al("limit", 0, 0, 100000)
    if limit:
        malzemeler = malzemeler[:limit]
    if request.args.get("counts") == "1":
        return jsonify(malzemeler)
    return jsonify([m["name"] for m in malzemeler])


@app.get("/api/stats")
def api_istatistik():
    return jsonify(db.istatistikler(get_db()))


# ------------------- API: Öneri (KNN) -------------------

@app.post("/api/recommend")
def api_oneri():
    """Gövde: {"ingredients": ["yumurta", "domates"], "k": 5, "category": ""}"""
    veri = request.get_json(silent=True) or {}
    malzemeler = veri.get("ingredients")
    if not isinstance(malzemeler, list) or not malzemeler or not all(isinstance(m, str) for m in malzemeler):
        return hata("'ingredients' boş olmayan bir metin listesi olmalıdır")
    if len(malzemeler) > 50:
        return hata("En fazla 50 malzeme seçilebilir")
    try:
        k = max(1, min(int(veri.get("k", 5)), 100))      # "daha fazla öneri" için en fazla 100
    except (TypeError, ValueError):
        return hata("'k' bir sayı olmalıdır")
    kategori = str(veri.get("category") or "").strip()

    sonuclar = get_model().oner(malzemeler, k=k, kategori=kategori)
    favoriler = db.favori_idleri(get_db())
    for s in sonuclar:
        s["is_favorite"] = s["id"] in favoriler
    return jsonify({"selected": malzemeler, "count": len(sonuclar), "recommendations": sonuclar})


@app.get("/api/recipes/<int:tarif_id>/similar")
def api_benzer_tarifler(tarif_id):
    """Bir tarife malzeme olarak en çok benzeyen tarifler (KNN). ?k=6"""
    k = sayi_al("k", 6, 1, 20)
    benzerler = get_model().benzer_tarifler(tarif_id, k=k)
    if benzerler is None:
        return hata("Tarif bulunamadı", 404)
    favoriler = db.favori_idleri(get_db())
    for b in benzerler:
        b["is_favorite"] = b["id"] in favoriler
    return jsonify({"recipe_id": tarif_id, "similar": benzerler})


@app.post("/api/makeable")
def api_yapilabilir():
    """Elindeki malzemelerle eksiksiz yapılabilecek tarifler, sayfa sayfa.
    Gövde: {"ingredients": ["yumurta", "domates"], "limit": 20, "offset": 0}"""
    veri = request.get_json(silent=True) or {}
    malzemeler = veri.get("ingredients")
    if not isinstance(malzemeler, list) or not malzemeler or not all(isinstance(m, str) for m in malzemeler):
        return hata("'ingredients' boş olmayan bir metin listesi olmalıdır")
    try:
        limit = max(1, min(int(veri.get("limit", 20)), 100))
        offset = max(0, int(veri.get("offset", 0)))
    except (TypeError, ValueError):
        return hata("'limit' ve 'offset' sayı olmalıdır")
    sonuc = get_model().yapilabilir_tarifler(malzemeler, limit=limit, offset=offset)
    favoriler = db.favori_idleri(get_db())
    for t in sonuc["recipes"]:
        t["is_favorite"] = t["id"] in favoriler
    return jsonify(sonuc)


@app.post("/api/next-ingredient")
def api_bir_malzeme_daha():
    """'Bir malzeme daha alsan…' önerisi. Gövde: {"ingredients": ["yumurta", "domates"], "k": 5}
    Yanıt: {"makeable_now": 3, "suggestions": [{"ingredient": "peynir", "complete": 12, "almost": 40,
            "examples": [{"id": 5, "name": "…"}]}]}"""
    veri = request.get_json(silent=True) or {}
    malzemeler = veri.get("ingredients")
    if not isinstance(malzemeler, list) or not malzemeler or not all(isinstance(m, str) for m in malzemeler):
        return hata("'ingredients' boş olmayan bir metin listesi olmalıdır")
    if len(malzemeler) > 50:
        return hata("En fazla 50 malzeme seçilebilir")
    try:
        k = max(1, min(int(veri.get("k", 5)), 10))
    except (TypeError, ValueError):
        return hata("'k' bir sayı olmalıdır")
    return jsonify(get_model().bir_malzeme_daha(malzemeler, k=k))


# ------------------- API: Favoriler -------------------

@app.get("/api/favorites")
def api_favoriler():
    return jsonify(db.favorileri_getir(get_db()))


@app.post("/api/favorites")
def api_favori_ekle():
    veri = request.get_json(silent=True) or {}
    try:
        tarif_id = int(veri.get("recipe_id"))
    except (TypeError, ValueError):
        return hata("Geçerli bir 'recipe_id' gönderilmelidir")
    if db.tarif_getir(get_db(), tarif_id) is None:
        return hata("Tarif bulunamadı", 404)
    yeni = db.favori_ekle(get_db(), tarif_id)
    mesaj = "Favorilere eklendi" if yeni else "Tarif zaten favorilerde"
    return jsonify({"message": mesaj, "recipe_id": tarif_id}), 201 if yeni else 200


@app.delete("/api/favorites/<int:tarif_id>")
def api_favori_sil(tarif_id):
    if not db.favori_sil(get_db(), tarif_id):
        return hata("Favori bulunamadı", 404)
    return jsonify({"message": "Favorilerden çıkarıldı", "recipe_id": tarif_id})


# Haftalık menü modülü (Tarık Okur) — /menu sayfası ve /api/menu-plan
from menu import bp as menu_bp  # noqa: E402
app.extensions["model_getir"] = get_model
app.register_blueprint(menu_bp)


def modeli_arka_planda_hazirla():
    """İlk kullanıcı beklemesin diye model sunucu açılırken arka planda yüklenir / eğitilir."""
    try:
        get_model()
        print(" * Öneri modeli hazır")
    except Exception as e:                       # veri yoksa vb. — ilk öneri isteğinde tekrar denenir
        print(f" * Öneri modeli hazırlanamadı: {e}")


if __name__ == "__main__":
    db.veritabanini_hazirla(app.config["DB_YOLU"], app.config["CSV_YOLU"])
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":     # debug modunda sadece asıl süreçte
        threading.Thread(target=modeli_arka_planda_hazirla, daemon=True).start()
    app.run(debug=True)
