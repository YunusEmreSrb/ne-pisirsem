"""
Ne Pişirsem? - İstek doğrulama yardımcıları (app.py ve menu.py ortak kullanır)
Sorumlu: Mustafa Mert Doğan

Hatalı girdide abort(400) çağrılır; app.py'deki hata yöneticisi bunu
{"error": "..."} biçiminde JSON yanıta çevirir.
"""

from flask import abort, request

EN_FAZLA_MALZEME = 50
EN_UZUN_MALZEME = 100        # bir malzeme adının en fazla karakter sayısı


def json_govdesi() -> dict:
    """İstek gövdesindeki JSON nesnesi; gövde yoksa, bozuksa ya da nesne değilse boş sözlük."""
    veri = request.get_json(silent=True)
    return veri if isinstance(veri, dict) else {}


def tam_sayi(ad, varsayilan, en_az=None, en_cok=None, veri=None, sinirla=True):
    """'ad' alanını veri verilirse JSON gövdesinden, verilmezse sorgu dizesinden (?ad=5) okur.
    JSON'da gerçek bir tam sayı beklenir: true/false, 7.9, 1e400, "5" kabul edilmez.
    Aralık dışındaki değer sinirla=True ise sınıra çekilir, değilse 400 döner."""
    if veri is None:
        deger = request.args.get(ad, varsayilan)
        if isinstance(deger, str):
            try:
                deger = int(deger)
            except ValueError:
                deger = None
    else:
        deger = veri.get(ad, varsayilan)
    if type(deger) is not int:                 # bool, int'in alt sınıfı olduğu için isinstance yetmez
        abort(400, description=f"'{ad}' bir tam sayı olmalıdır")
    kucuk = en_az is not None and deger < en_az
    buyuk = en_cok is not None and deger > en_cok
    if (kucuk or buyuk) and not sinirla:
        abort(400, description=f"'{ad}' {en_az} ile {en_cok} arasında olmalıdır")
    return en_az if kucuk else en_cok if buyuk else deger


def malzeme_listesi(veri) -> list:
    """JSON gövdesindeki 'ingredients' alanı: 1–50 elemanlı, makul uzunlukta metinlerden oluşan liste."""
    malzemeler = veri.get("ingredients")
    if not isinstance(malzemeler, list) or not malzemeler or not all(isinstance(m, str) for m in malzemeler):
        abort(400, description="'ingredients' boş olmayan bir metin listesi olmalıdır")
    if len(malzemeler) > EN_FAZLA_MALZEME:
        abort(400, description=f"En fazla {EN_FAZLA_MALZEME} malzeme seçilebilir")
    if any(len(m) > EN_UZUN_MALZEME for m in malzemeler):
        abort(400, description=f"Malzeme adı en fazla {EN_UZUN_MALZEME} karakter olabilir")
    return malzemeler
