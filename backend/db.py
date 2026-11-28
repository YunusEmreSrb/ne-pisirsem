"""
Ne Pişirsem? - SQLite veritabanı işlemleri
Sorumlu: Mustafa Mert Doğan

Çalıştırma (tabloları oluşturup temiz veriyi yükler):
    python backend/db.py
"""

import csv
import os
import sqlite3

BACKEND_DIZINI = os.path.dirname(os.path.abspath(__file__))
PROJE_KOKU = os.path.dirname(BACKEND_DIZINI)
DB_YOLU = os.path.join(BACKEND_DIZINI, "ne_pisirsem.db")
SEMA_YOLU = os.path.join(BACKEND_DIZINI, "schema.sql")
CSV_YOLU = os.path.join(PROJE_KOKU, "data", "processed", "recipes_clean.csv")


def baglanti_al(db_yolu: str = DB_YOLU) -> sqlite3.Connection:
    conn = sqlite3.connect(db_yolu)
    conn.row_factory = sqlite3.Row          # satırlara sözlük gibi erişim
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def tablolari_olustur(conn: sqlite3.Connection) -> None:
    with open(SEMA_YOLU, encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()


def tarifleri_yukle(conn: sqlite3.Connection, csv_yolu: str = CSV_YOLU) -> int:
    """Temizlenmiş CSV'deki tarifleri recipes tablosuna aktarır (varsa günceller)."""
    if not os.path.exists(csv_yolu):
        print(f"UYARI: {csv_yolu} bulunamadı. Önce preprocessing/clean_data.py çalıştırılmalı.")
        return 0
    with open(csv_yolu, encoding="utf-8") as f:
        satirlar = [
            (int(r["id"]), r["name"], r["category"], r["ingredients"], r["ingredients_clean"], r["instructions"])
            for r in csv.DictReader(f)
        ]
    conn.executemany(
        """INSERT OR REPLACE INTO recipes (id, name, category, ingredients, ingredients_clean, instructions)
           VALUES (?, ?, ?, ?, ?, ?)""",
        satirlar,
    )
    conn.commit()
    return len(satirlar)


def veritabanini_hazirla(db_yolu: str = DB_YOLU) -> None:
    conn = baglanti_al(db_yolu)
    tablolari_olustur(conn)
    if conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0] == 0:
        n = tarifleri_yukle(conn)
        print(f"Veritabanına {n} tarif yüklendi.")
    conn.close()


# ---------- Tarif sorguları ----------

def tarif_satirini_sozluge_cevir(satir: sqlite3.Row) -> dict:
    d = dict(satir)
    d["ingredient_list"] = d["ingredients_clean"].split("|") if d.get("ingredients_clean") else []
    return d


def tarifleri_getir(conn, arama: str = "", kategori: str = "", limit: int = 20, offset: int = 0):
    sorgu = "SELECT * FROM recipes WHERE 1=1"
    params = []
    if arama:
        sorgu += " AND name LIKE ?"
        params.append(f"%{arama}%")
    if kategori:
        sorgu += " AND category = ?"
        params.append(kategori)
    toplam = conn.execute(sorgu.replace("SELECT *", "SELECT COUNT(*)"), params).fetchone()[0]
    sorgu += " ORDER BY name LIMIT ? OFFSET ?"
    params += [limit, offset]
    satirlar = conn.execute(sorgu, params).fetchall()
    return toplam, [tarif_satirini_sozluge_cevir(s) for s in satirlar]


def tarif_getir(conn, tarif_id: int):
    s = conn.execute("SELECT * FROM recipes WHERE id = ?", (tarif_id,)).fetchone()
    return tarif_satirini_sozluge_cevir(s) if s else None


def kategorileri_getir(conn):
    return [r[0] for r in conn.execute("SELECT DISTINCT category FROM recipes ORDER BY category")]


def malzemeleri_getir(conn):
    tum = set()
    for (m,) in conn.execute("SELECT ingredients_clean FROM recipes"):
        tum.update(x for x in m.split("|") if x)
    return sorted(tum)


# ---------- Favori işlemleri ----------

def favorileri_getir(conn):
    satirlar = conn.execute(
        """SELECT r.*, f.created_at AS favorited_at FROM favorites f
           JOIN recipes r ON r.id = f.recipe_id ORDER BY f.created_at DESC"""
    ).fetchall()
    return [tarif_satirini_sozluge_cevir(s) for s in satirlar]


def favori_ekle(conn, tarif_id: int) -> bool:
    conn.execute("INSERT OR IGNORE INTO favorites (recipe_id) VALUES (?)", (tarif_id,))
    conn.commit()
    return True


def favori_sil(conn, tarif_id: int) -> bool:
    cur = conn.execute("DELETE FROM favorites WHERE recipe_id = ?", (tarif_id,))
    conn.commit()
    return cur.rowcount > 0


if __name__ == "__main__":
    veritabanini_hazirla()
    c = baglanti_al()
    print("Tarif sayısı:", c.execute("SELECT COUNT(*) FROM recipes").fetchone()[0])
    print("Kategoriler:", kategorileri_getir(c))
    c.close()
