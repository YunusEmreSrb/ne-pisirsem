"""
Ne Pişirsem? - SQLite veritabanı işlemleri
Sorumlu: Mustafa Mert Doğan

Çalıştırma (tabloları oluşturup temiz veriyi yükler):
    python backend/db.py
"""

import os
import sqlite3
import sys
from collections import Counter

BACKEND_DIZINI = os.path.dirname(os.path.abspath(__file__))
PROJE_KOKU = os.path.dirname(BACKEND_DIZINI)
DB_YOLU = os.path.join(BACKEND_DIZINI, "ne_pisirsem.db")
SEMA_YOLU = os.path.join(BACKEND_DIZINI, "schema.sql")
CSV_YOLU = os.path.join(PROJE_KOKU, "data", "processed", "recipes_clean.csv.gz")

sys.path.insert(0, PROJE_KOKU)
from preprocessing.clean_data import turkce_kucuk_harf  # noqa: E402

# SQLite INTEGER 64 bitliktir; bu aralık dışındaki id'ler hiçbir kayda karşılık gelmez.
SQLITE_EN_KUCUK, SQLITE_EN_BUYUK = -2**63, 2**63 - 1


def tr_kucuk(metin):
    """SQLite'ın LOWER/LIKE fonksiyonları Türkçe harfleri (Ç, Ş, İ…) küçültmez."""
    return None if metin is None else turkce_kucuk_harf(metin)


def id_gecerli(tarif_id: int) -> bool:
    """SQLite'a bağlanabilecek bir tam sayı mı? (Daha büyüğü sorguda OverflowError verir.)"""
    return SQLITE_EN_KUCUK <= tarif_id <= SQLITE_EN_BUYUK


def baglanti_al(db_yolu: str = DB_YOLU) -> sqlite3.Connection:
    conn = sqlite3.connect(db_yolu)
    conn.row_factory = sqlite3.Row          # satırlara sözlük gibi erişim
    conn.execute("PRAGMA foreign_keys = ON")
    conn.create_function("TR_KUCUK", 1, tr_kucuk, deterministic=True)
    return conn


def tablolari_olustur(conn: sqlite3.Connection) -> None:
    with open(SEMA_YOLU, encoding="utf-8") as f:
        conn.executescript(f.read())
    # Eski sürümle oluşturulmuş veritabanlarına yeni sütunu ekle (göç / migration)
    sutunlar = {r[1] for r in conn.execute("PRAGMA table_info(recipes)")}
    if "category_source" not in sutunlar:
        conn.execute("ALTER TABLE recipes ADD COLUMN category_source TEXT NOT NULL DEFAULT 'veri'")
    conn.commit()


def veritabanini_hazirla(db_yolu: str = DB_YOLU, csv_yolu: str = None) -> None:
    """Tabloları oluşturur; tarif tablosu boşsa Kasım Can'ın aktarım betiğiyle veriyi yükler."""
    csv_yolu = csv_yolu or CSV_YOLU
    conn = baglanti_al(db_yolu)
    tablolari_olustur(conn)
    bos = conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0] == 0
    conn.close()
    if bos:
        from preprocessing.import_to_sqlite import aktar
        if not os.path.exists(csv_yolu):
            print(f"UYARI: {csv_yolu} yok. Önce: python preprocessing/clean_data.py")
            return
        n = aktar(csv_yolu, db_yolu, SEMA_YOLU)
        print(f"Veritabanına {n} tarif yüklendi.")


# ---------- Tarif sorguları ----------

def tarif_satirini_sozluge_cevir(satir: sqlite3.Row) -> dict:
    d = dict(satir)
    d["ingredient_list"] = d["ingredients_clean"].split("|") if d.get("ingredients_clean") else []
    if "is_favorite" in d:
        d["is_favorite"] = bool(d["is_favorite"])
    return d


FAVORI_SUTUNU = "EXISTS(SELECT 1 FROM favorites f WHERE f.recipe_id = recipes.id) AS is_favorite"


def tarifleri_getir(conn, arama: str = "", kategori: str = "", limit: int = 20, offset: int = 0):
    kosul = " WHERE 1=1"
    params = []
    if arama:
        kosul += " AND TR_KUCUK(name) LIKE ?"
        params.append(f"%{tr_kucuk(arama)}%")
    if kategori:
        kosul += " AND category = ?"
        params.append(kategori)
    toplam = conn.execute("SELECT COUNT(*) FROM recipes" + kosul, params).fetchone()[0]
    # Aranan kelimeyle başlayan tarifler önce gelsin
    siralama = " ORDER BY (TR_KUCUK(name) LIKE ?) DESC, name" if arama else " ORDER BY name"
    sira_param = [f"{tr_kucuk(arama)}%"] if arama else []
    satirlar = conn.execute(
        f"SELECT *, {FAVORI_SUTUNU} FROM recipes" + kosul + siralama + " LIMIT ? OFFSET ?",
        params + sira_param + [limit, offset],
    ).fetchall()
    return toplam, [tarif_satirini_sozluge_cevir(s) for s in satirlar]


def tarif_getir(conn, tarif_id: int):
    if not id_gecerli(tarif_id):
        return None
    s = conn.execute(f"SELECT *, {FAVORI_SUTUNU} FROM recipes WHERE id = ?", (tarif_id,)).fetchone()
    return tarif_satirini_sozluge_cevir(s) if s else None


def kategorileri_getir(conn):
    return [r[0] for r in conn.execute("SELECT DISTINCT category FROM recipes ORDER BY category")]


_malzeme_onbellek = {}


def malzemeleri_getir(conn):
    """Tüm malzemeleri, geçtikleri tarif sayısına göre (en sık önce) döndürür.
    74 bin tarifte her istekte yeniden saymamak için sonuç önbelleğe alınır."""
    anahtar = conn.execute("SELECT COUNT(*), COALESCE(MAX(id), 0) FROM recipes").fetchone()
    anahtar = (conn.execute("PRAGMA database_list").fetchone()[2],) + tuple(anahtar)
    if anahtar not in _malzeme_onbellek:
        sayac = Counter()
        for (m,) in conn.execute("SELECT ingredients_clean FROM recipes"):
            sayac.update(x for x in m.split("|") if x)
        _malzeme_onbellek.clear()
        _malzeme_onbellek[anahtar] = [{"name": ad, "count": n}
                                      for ad, n in sorted(sayac.items(), key=lambda x: (-x[1], tr_kucuk(x[0])))]
    return _malzeme_onbellek[anahtar]


def istatistikler(conn):
    return {
        "recipe_count": conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0],
        "model_categorized": conn.execute(
            "SELECT COUNT(*) FROM recipes WHERE category_source = 'model'").fetchone()[0],
        "favorite_count": conn.execute("SELECT COUNT(*) FROM favorites").fetchone()[0],
        "categories": {r[0]: r[1] for r in conn.execute(
            "SELECT category, COUNT(*) FROM recipes GROUP BY category ORDER BY COUNT(*) DESC")},
    }


# ---------- Favori işlemleri ----------

def favorileri_getir(conn):
    satirlar = conn.execute(
        """SELECT r.*, 1 AS is_favorite, f.created_at AS favorited_at FROM favorites f
           JOIN recipes r ON r.id = f.recipe_id ORDER BY f.created_at DESC, f.id DESC"""
    ).fetchall()
    return [tarif_satirini_sozluge_cevir(s) for s in satirlar]


def favori_idleri(conn) -> set:
    return {r[0] for r in conn.execute("SELECT recipe_id FROM favorites")}


def favori_ekle(conn, tarif_id: int) -> bool:
    """Eklendiyse True, zaten favorideyse False döndürür."""
    cur = conn.execute("INSERT OR IGNORE INTO favorites (recipe_id) VALUES (?)", (tarif_id,))
    conn.commit()
    return cur.rowcount > 0


def favori_sil(conn, tarif_id: int) -> bool:
    if not id_gecerli(tarif_id):
        return False
    cur = conn.execute("DELETE FROM favorites WHERE recipe_id = ?", (tarif_id,))
    conn.commit()
    return cur.rowcount > 0


if __name__ == "__main__":
    veritabanini_hazirla()
    c = baglanti_al()
    print(istatistikler(c))
    c.close()
