"""Projedeki tüm testleri sırayla çalıştırır. Kullanım: python run_tests.py"""
import os
import subprocess
import sys

KOK = os.path.dirname(os.path.abspath(__file__))
TESTLER = [
    ("Veri ön işleme ve SQLite aktarımı (Kasım Can)", "preprocessing/test_clean_data.py"),
    ("Kategori tahmin modeli (Kasım Can)", "ml/test_category_model.py"),
    ("KNN öneri modeli (Yunus Emre)", "ml/test_recommender.py"),
    ("Haftalık menü algoritması (Tarık)", "ml/test_menu_planlayici.py"),
    ("Flask backend API (Mustafa Mert)", "backend/test_api.py"),
    ("Haftalık menü API (Tarık)", "backend/test_menu.py"),
    ("Uçtan uca senaryo (ortak)", "tests/test_uctan_uca.py"),
]

basarisiz = []
for ad, dosya in TESTLER:
    print(f"\n=== {ad} ===")
    sonuc = subprocess.run([sys.executable, dosya], cwd=KOK,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if sonuc.returncode != 0:
        basarisiz.append(ad)

print("\n" + "=" * 50)
if basarisiz:
    print("BAŞARISIZ:", ", ".join(basarisiz))
    sys.exit(1)
print(f"Tüm test grupları geçti ✔ ({len(TESTLER)}/{len(TESTLER)})")
