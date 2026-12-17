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

from flask import Blueprint, current_app, jsonify, render_template

from dogrulama import json_govdesi, malzeme_listesi, tam_sayi

bp = Blueprint("menu", __name__)

EN_FAZLA_GUN = 14


def _hata(mesaj, kod=400):
    return jsonify({"error": mesaj}), kod


def _model():
    return current_app.extensions["model_getir"]()


@bp.route("/menu")
def menu_sayfasi():
    return render_template("menu.html")


@bp.post("/api/menu-plan")
def api_menu_plan():
    veri = json_govdesi()
    malzemeler = malzeme_listesi(veri)
    gun = tam_sayi("days", 7, 1, EN_FAZLA_GUN, veri, sinirla=False)
    cesitli = veri.get("diverse", True)
    if not isinstance(cesitli, bool):
        return _hata("'diverse' true ya da false olmalıdır")

    from ml.menu_planlayici import haftalik_menu
    menu = haftalik_menu(_model(), malzemeler, gun_sayisi=gun, farkli_kategori=cesitli)
    if not menu["days"]:
        return _hata("Bu malzemelerle menü oluşturulamadı. Birkaç malzeme daha ekleyin.", 422)
    return jsonify(menu)
