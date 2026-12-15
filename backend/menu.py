"""
Ne Pişirsem? - Haftalık Menü modülü (Flask Blueprint)
Sorumlu: Tarık Okur

Sayfa : /menu
API   : POST /api/menu-plan
        Gövde : {"ingredients": ["yumurta", "domates"], "days": 7, "diverse": true}
        Yanıt : {"days": [...], "shopping_list": [...], "summary": {...}}

Menü algoritması ml/menu_planlayici.py dosyasındadır. Öneri modeline app.py'nin
uygulamaya kaydettiği "model_getir" fonksiyonuyla ulaşılır (app.extensions).
"""

from flask import Blueprint, current_app, jsonify, render_template, request

bp = Blueprint("menu", __name__)

EN_FAZLA_GUN = 14
EN_FAZLA_MALZEME = 50


def _hata(mesaj, kod=400):
    return jsonify({"error": mesaj}), kod


def _model():
    return current_app.extensions["model_getir"]()


@bp.route("/menu")
def menu_sayfasi():
    return render_template("menu.html")


@bp.post("/api/menu-plan")
def api_menu_plan():
    veri = request.get_json(silent=True) or {}
    malzemeler = veri.get("ingredients")
    if not isinstance(malzemeler, list) or not malzemeler or not all(isinstance(m, str) for m in malzemeler):
        return _hata("'ingredients' boş olmayan bir metin listesi olmalıdır")
    if len(malzemeler) > EN_FAZLA_MALZEME:
        return _hata(f"En fazla {EN_FAZLA_MALZEME} malzeme seçilebilir")
    try:
        gun = int(veri.get("days", 7))
    except (TypeError, ValueError):
        return _hata("'days' bir sayı olmalıdır")
    if not 1 <= gun <= EN_FAZLA_GUN:
        return _hata(f"'days' 1 ile {EN_FAZLA_GUN} arasında olmalıdır")
    cesitli = veri.get("diverse", True)
    if not isinstance(cesitli, bool):
        return _hata("'diverse' true ya da false olmalıdır")

    from ml.menu_planlayici import haftalik_menu
    menu = haftalik_menu(_model(), malzemeler, gun_sayisi=gun, farkli_kategori=cesitli)
    if not menu["days"]:
        return _hata("Bu malzemelerle menü oluşturulamadı. Birkaç malzeme daha ekleyin.", 422)
    return jsonify(menu)
