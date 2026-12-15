"""
Ne Pişirsem? - Temiz veriyi SQLite veritabanına aktarma
Sorumlu: Kasım Can Yıldırım

clean_data.py'nin ürettiği recipes_clean.csv.gz dosyasını, Mustafa Mert'in
backend/schema.sql dosyasındaki tablo yapısına göre SQLite'a aktarır ve
aktarımın doğru yapıldığını kontrol eder.

Kullanım:
    python preprocessing/import_to_sqlite.py            # varsayılan yollarla aktar
    python preprocessing/import_to_sqlite.py --reset    # tarifleri silip baştan aktar
"""

import argparse
import os
import sqlite3

import pandas as pd

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VARSAYILAN_CSV = os.path.join(PROJE_KOKU, "data", "processed", "recipes_clean.csv.gz")
VARSAYILAN_DB = os.path.join(PROJE_KOKU, "backend", "ne_pisirsem.db")
SEMA_YOLU = os.path.join(PROJE_KOKU, "backend", "schema.sql")

GEREKLI_SUTUNLAR = ["id", "name", "category", "ingredients", "ingredients_clean", "instructions"]
# Eski CSV'lerde olmayabilir; yoksa "veri" kabul edilir
ISTEGE_BAGLI_SUTUNLAR = {"category_source": "veri"}
PARCA_BOYUTU = 5000   # büyük veri setinde belleği yormamak için parça parça yazılır


def csv_oku(csv_yolu: str) -> pd.DataFrame:
    if not os.path.exists(csv_yolu):
        raise FileNotFoundError(f"{csv_yolu} bulunamadı. Önce: python preprocessing/clean_data.py")
    df = pd.read_csv(csv_yolu, dtype={"id": int})
    eksik = [s for s in GEREKLI_SUTUNLAR if s not in df.columns]
    if eksik:
        raise ValueError(f"CSV'de eksik sütunlar var: {eksik}")
    for sutun, varsayilan in ISTEGE_BAGLI_SUTUNLAR.items():
        if sutun not in df.columns:
            df[sutun] = varsayilan
    return df[GEREKLI_SUTUNLAR + list(ISTEGE_BAGLI_SUTUNLAR)].fillna("")


def eksik_sutunlari_ekle(conn: sqlite3.Connection) -> None:
    """Eski sürümle oluşturulmuş veritabanında yeni sütunlar yoksa ekler."""
    mevcut = {r[1] for r in conn.execute("PRAGMA table_info(recipes)")}
    for sutun, varsayilan in ISTEGE_BAGLI_SUTUNLAR.items():
        if sutun not in mevcut:
            conn.execute(f"ALTER TABLE recipes ADD COLUMN {sutun} TEXT NOT NULL DEFAULT '{varsayilan}'")


def aktar(csv_yolu: str = VARSAYILAN_CSV, db_yolu: str = VARSAYILAN_DB,
          sema_yolu: str = SEMA_YOLU, sifirla: bool = False) -> int:
    """CSV'deki tarifleri recipes tablosuna yazar. Aktarılan tarif sayısını döndürür."""
    df = csv_oku(csv_yolu)
    conn = sqlite3.connect(db_yolu)
    try:
        with open(sema_yolu, encoding="utf-8") as f:
            conn.executescript(f.read())
        eksik_sutunlari_ekle(conn)
        if sifirla:
            conn.execute("DELETE FROM favorites")
            conn.execute("DELETE FROM recipes")
        satirlar = list(df.itertuples(index=False, name=None))
        for i in range(0, len(satirlar), PARCA_BOYUTU):
            conn.executemany(
                """INSERT OR REPLACE INTO recipes
                   (id, name, category, ingredients, ingredients_clean, instructions, category_source)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                satirlar[i:i + PARCA_BOYUTU],
            )
        conn.commit()
    finally:
        conn.close()
    return len(df)


def dogrula(csv_yolu: str = VARSAYILAN_CSV, db_yolu: str = VARSAYILAN_DB) -> list:
    """Aktarım sonrası kontroller. Hata listesi döndürür (boş liste = sorun yok)."""
    df = csv_oku(csv_yolu)
    conn = sqlite3.connect(db_yolu)
    hatalar = []
    try:
        db_sayisi = conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0]
        if db_sayisi < len(df):
            hatalar.append(f"Tarif sayısı tutmuyor: CSV={len(df)}, DB={db_sayisi}")

        bos = conn.execute(
            """SELECT COUNT(*) FROM recipes WHERE TRIM(name)='' OR TRIM(ingredients_clean)=''
               OR TRIM(instructions)=''"""
        ).fetchone()[0]
        if bos:
            hatalar.append(f"{bos} tarifte boş alan var")

        db_idler = {r[0] for r in conn.execute("SELECT id FROM recipes")}
        kayip = set(df["id"]) - db_idler
        if kayip:
            hatalar.append(f"DB'ye aktarılmayan id'ler: {sorted(kayip)[:10]}")

        ornek = df.sample(min(20, len(df)), random_state=0)
        for _, r in ornek.iterrows():
            db_satir = conn.execute("SELECT name, ingredients_clean FROM recipes WHERE id=?",
                                    (int(r["id"]),)).fetchone()
            if db_satir != (r["name"], r["ingredients_clean"]):
                hatalar.append(f"id={r['id']} içeriği CSV ile aynı değil")
    finally:
        conn.close()
    return hatalar


def main():
    ap = argparse.ArgumentParser(description="Temiz tarif verisini SQLite'a aktarır")
    ap.add_argument("--csv", default=VARSAYILAN_CSV)
    ap.add_argument("--db", default=VARSAYILAN_DB)
    ap.add_argument("--reset", action="store_true", help="Mevcut tarif ve favorileri silip baştan aktar")
    args = ap.parse_args()

    n = aktar(args.csv, args.db, sifirla=args.reset)
    print(f"{n} tarif aktarıldı → {args.db}")
    hatalar = dogrula(args.csv, args.db)
    if hatalar:
        print("Aktarım kontrolünde sorun bulundu:")
        for h in hatalar:
            print("  -", h)
        raise SystemExit(1)
    print("Aktarım kontrolü başarılı ✔")


if __name__ == "__main__":
    main()
