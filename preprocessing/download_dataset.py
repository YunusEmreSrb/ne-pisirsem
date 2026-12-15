"""
Ne Pişirsem? - Turkish Recipe Corpus veri setini indirme
Sorumlu: Kasım Can Yıldırım

Hugging Face'teki Ethosoft/Turkish-Recipe-Corpus veri setinin "structured"
yapılandırmasını indirir. train / validation / test parçalarını birleştirip
data/raw/turkish_recipe_corpus.parquet dosyasına kaydeder.

Gereken paket: pip install datasets
Kullanım:
    python preprocessing/download_dataset.py
    python preprocessing/download_dataset.py --csv      # ayrıca CSV olarak da kaydet
Sonra:
    python preprocessing/clean_data.py
"""

import argparse
import os

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIKTI_YOLU = os.path.join(PROJE_KOKU, "data", "raw", "turkish_recipe_corpus.parquet")
VERI_SETI = "Ethosoft/Turkish-Recipe-Corpus"
YAPILANDIRMA = "structured"


def indir(cikti_yolu: str = CIKTI_YOLU, csv_de: bool = False):
    try:
        from datasets import concatenate_datasets, load_dataset
    except ImportError:
        raise SystemExit("'datasets' paketi yüklü değil. Önce: pip install datasets")

    print(f"İndiriliyor: {VERI_SETI} ({YAPILANDIRMA})… (ilk seferde birkaç dakika sürebilir)")
    ds = load_dataset(VERI_SETI, YAPILANDIRMA)
    print(ds)

    # Öneri sistemi için train/validation/test ayrımına gerek yok: tüm tarifler kullanılır.
    tum = concatenate_datasets([ds[parca] for parca in ds.keys()])
    df = tum.to_pandas()

    os.makedirs(os.path.dirname(cikti_yolu), exist_ok=True)
    df.to_parquet(cikti_yolu, index=False)
    print(f"\n{len(df)} tarif kaydedildi → {cikti_yolu}")
    print("Sütunlar:", list(df.columns))
    print("Kategoriler:\n", df["category"].value_counts().to_string())

    if csv_de:
        csv_yolu = cikti_yolu.replace(".parquet", ".csv")
        df.to_csv(csv_yolu, index=False)
        print(f"CSV olarak da kaydedildi → {csv_yolu}")
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Turkish Recipe Corpus'u indirir")
    ap.add_argument("--output", default=CIKTI_YOLU)
    ap.add_argument("--csv", action="store_true", help="Ayrıca CSV olarak kaydet")
    args = ap.parse_args()
    indir(args.output, args.csv)
