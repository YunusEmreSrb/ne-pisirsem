"""
Ne Pişirsem? - Haftalık Menü Planlayıcı (malzeme israfını en aza indiren menü optimizasyonu)
Sorumlu: Tarık Okur

Problem:
    Kullanıcının elinde bazı malzemeler var. N günlük (varsayılan 7) bir menü seçilecek.
    Amaç: markete gidip alınması gereken FARKLI malzeme sayısını en aza indirmek.
    Pazartesi alınan krema çarşamba da kullanılırsa israf azalır.

Yöntem (iki aşama):
    1) Aday tarifler (KNN): Yunus Emre'nin KNN öneri modeliyle kullanıcının malzemelerine
       en çok benzeyen tarifler bulunur: genel olarak en benzer 200 tarif + çeşitlilik için
       her kategorinin kendi KNN modelinden en benzer 30 tarif.
    2) Açgözlü (greedy) seçim: Her gün için adaylar arasından "maliyeti" en düşük tarif seçilir.
         maliyet = yeni alınacak malzeme sayısı
                   − 0,5 × evdeki malzemelerden kullandığı
                   − 0,25 × önceki günlerde alınıp tekrar kullandığı
                   + kategori cezası (aynı kategori daha önce seçildiyse, çeşitlilik için)
       Seçilen tarifin eksik malzemeleri "alınanlar" kümesine eklenir; sonraki günlerde
       bu malzemeler artık bedava sayılır. Böylece algoritma malzemeleri günler arasında
       ortak kullanan tarifleri tercih eder.

Karşılaştırma (taban çizgisi):
    Aynı sayıda tarif sadece KNN benzerlik sırasına göre seçilseydi kaç farklı malzeme
    alınması gerekirdi? İkisi arasındaki fark algoritmanın sağladığı tasarruftur.

Kullanım:
    python ml/menu_planlayici.py yumurta domates peynir patates soğan
"""

import os
import sys

# "python ml/menu_planlayici.py" ile doğrudan çalıştırıldığında da ml/ ve preprocessing/ paketleri bulunsun
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ml.recommender import TEMEL_MALZEMELER  # noqa: E402
from preprocessing.clean_data import turkce_kucuk_harf  # noqa: E402

GUN_ADLARI = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

# Maliyet fonksiyonunun ağırlıkları
EV_ODULU = 0.5           # evdeki bir malzemeyi kullanmak maliyeti bu kadar azaltır
TEKRAR_ODULU = 0.25      # önceki günlerde alınan bir malzemeyi tekrar kullanmak
KATEGORI_CEZASI = 1.5    # aynı kategoriden her önceki seçim için ek maliyet
EN_AZ_MALZEME = 3        # "patates + yağ" gibi çok basit tarifler menüye alınmaz
VARSAYILAN_HARIC = ("İçecek",)


def gun_adi(gun: int) -> str:
    """1 → Pazartesi … 7 → Pazar, 8 → 2. hafta Pazartesi."""
    hafta, sira = divmod(gun - 1, 7)
    return GUN_ADLARI[sira] if hafta == 0 else f"{hafta + 1}. hafta {GUN_ADLARI[sira]}"


def aday_tarifler(model, malzemeler, aday_sayisi=200, kategori_basina=30,
                  haric_kategoriler=VARSAYILAN_HARIC):
    """KNN ile kullanıcının malzemelerine en çok benzeyen tarifler (menüye uygun olanlar).
    Liste genel benzerlik sırasıyla başlar (taban çizgisi bu sırayı kullanır), ardından
    her kategoriden en benzer tarifler eklenir; böylece tek kategoriye sıkışılmaz.
    Genel benzerlik listesinden gelen adaylar "genel": True ile işaretlenir."""
    oneriler = list(model.oner(malzemeler, k=aday_sayisi))
    genel_sayisi = len(oneriler)
    for kategori in sorted(model.kategori_knn):
        if kategori not in haric_kategoriler and kategori != "Diğer":
            oneriler += model.oner(malzemeler, k=kategori_basina, kategori=kategori)
    adaylar, gorulen_adlar = [], set()
    for sira, oneri in enumerate(oneriler):
        if oneri["category"] in haric_kategoriler:
            continue
        gerekli = set(oneri["matched"]) | set(oneri["missing"])
        if len(gerekli) < EN_AZ_MALZEME:
            continue
        ad = turkce_kucuk_harf(oneri["name"].strip())
        if ad in gorulen_adlar:                    # aynı adlı tarifin iki farklı versiyonu
            continue
        gorulen_adlar.add(ad)
        adaylar.append({"id": oneri["id"], "name": oneri["name"], "category": oneri["category"],
                        "similarity": oneri["similarity"], "malzemeler": gerekli, "basic": oneri["basic"],
                        "genel": sira < genel_sayisi})
    return adaylar


def maliyet(aday, evdekiler, alinanlar, kategori_sayilari, farkli_kategori=True):
    """Bir tarifi seçmenin maliyeti (küçük olan daha iyi)."""
    yeni = aday["malzemeler"] - evdekiler - alinanlar
    evden = aday["malzemeler"] & evdekiler
    tekrar = aday["malzemeler"] & alinanlar
    ceza = KATEGORI_CEZASI * kategori_sayilari.get(aday["category"], 0) if farkli_kategori else 0
    return len(yeni) - EV_ODULU * len(evden) - TEKRAR_ODULU * len(tekrar) + ceza


def alinacak_malzeme_sayisi(tarifler, evdekiler):
    """Bir tarif listesi için markete gidip alınması gereken farklı malzeme sayısı."""
    gerekli = set()
    for t in tarifler:
        gerekli |= t["malzemeler"]
    return len(gerekli - evdekiler)


def haftalik_menu(model, malzemeler, gun_sayisi=7, farkli_kategori=True,
                  aday_sayisi=200, haric_kategoriler=VARSAYILAN_HARIC):
    """Kullanıcının malzemelerine göre gun_sayisi günlük menü hazırlar."""
    evdekiler = set(model.normalize(malzemeler)) - TEMEL_MALZEMELER
    adaylar = aday_tarifler(model, malzemeler, aday_sayisi, haric_kategoriler=haric_kategoriler)
    # Taban çizgisi için sadece genel benzerlik sırasındaki adaylar (kategori ekleri hariç)
    genel_sira = [a for a in adaylar if a["genel"]]
    if not adaylar:
        return {"days": [], "shopping_list": [], "summary": None}

    secilenler, alinanlar, kategori_sayilari = [], set(), {}
    alindigi_gun = {}                              # malzeme → ilk alındığı gün
    kalan = list(adaylar)
    for gun in range(1, gun_sayisi + 1):
        if not kalan:
            break
        # Açgözlü adım: bugünün en düşük maliyetli tarifi (eşitlikte daha benzer olan)
        en_iyi = min(kalan, key=lambda a: (maliyet(a, evdekiler, alinanlar, kategori_sayilari, farkli_kategori),
                                           -a["similarity"], a["id"]))
        kalan.remove(en_iyi)
        yeni = sorted(en_iyi["malzemeler"] - evdekiler - alinanlar)
        for m in yeni:
            alindigi_gun[m] = gun
        secilenler.append({
            "day": gun,
            "day_name": gun_adi(gun),
            "recipe": {k: en_iyi[k] for k in ("id", "name", "category", "similarity")},
            "from_home": sorted(en_iyi["malzemeler"] & evdekiler),
            "reused": [{"ingredient": m, "bought_on": alindigi_gun[m]}
                       for m in sorted(en_iyi["malzemeler"] & alinanlar)],
            "to_buy": yeni,
            "basic": en_iyi["basic"],
        })
        alinanlar |= set(yeni)
        kategori_sayilari[en_iyi["category"]] = kategori_sayilari.get(en_iyi["category"], 0) + 1

    # Alışveriş listesi: her malzeme hangi günlerde kullanılıyor
    kullanildigi = {}
    for s in secilenler:
        for m in s["to_buy"] + [r["ingredient"] for r in s["reused"]]:
            kullanildigi.setdefault(m, []).append(s["day"])
    alisveris = sorted(({"ingredient": m, "days": g} for m, g in kullanildigi.items()),
                       key=lambda x: (-len(x["days"]), x["ingredient"]))

    # Taban çizgisi: aynı sayıda tarif sadece benzerlik sırasına göre seçilseydi
    taban = alinacak_malzeme_sayisi(genel_sira[:len(secilenler)], evdekiler)
    toplam_yeni = len(alinanlar)
    ozet = {
        "days_planned": len(secilenler),
        "new_ingredients": toplam_yeni,
        "baseline_new_ingredients": taban,
        "saved_ingredients": taban - toplam_yeni,
        "home_ingredients_used": len(set().union(*(set(s["from_home"]) for s in secilenler)) if secilenler else 0),
        "reused_ingredients": sum(1 for m in kullanildigi.values() if len(m) > 1),
        "categories": len(kategori_sayilari),
    }
    return {"days": secilenler, "shopping_list": alisveris, "summary": ozet}


if __name__ == "__main__":
    import pandas as pd
    from ml.recommender import VERI_YOLU, TarifOnerici

    secim = sys.argv[1:] or ["yumurta", "domates", "peynir", "patates", "soğan", "un"]
    model = TarifOnerici().egit(pd.read_csv(VERI_YOLU))
    menu = haftalik_menu(model, secim)
    print(f"\nEvdeki malzemeler: {', '.join(secim)}\n")
    for g in menu["days"]:
        tekrar = ", ".join(f"{r['ingredient']} ({gun_adi(r['bought_on'])})" for r in g["reused"]) or "-"
        print(f"{g['day_name']:<10} {g['recipe']['name']:<30} [{g['recipe']['category']}]")
        print(f"{'':<10} evden: {', '.join(g['from_home']) or '-'} | tekrar: {tekrar} | "
              f"alınacak: {', '.join(g['to_buy']) or '-'}")
    o = menu["summary"]
    if o:
        print(f"\nAlınacak farklı malzeme: {o['new_ingredients']} "
              f"(sadece benzerliğe göre seçilseydi: {o['baseline_new_ingredients']}, "
              f"tasarruf: {o['saved_ingredients']})")
        print("Alışveriş listesi:", ", ".join(f"{a['ingredient']} ({len(a['days'])} gün)"
                                                for a in menu["shopping_list"]))
