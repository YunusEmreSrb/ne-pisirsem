"""
Ne Pişirsem? - Veri Ön İşleme Betiği
Sorumlu: Kasım Can Yıldırım

Turkish Recipe Corpus veri setini okur, gereksiz sütunları atar,
eksik / hatalı / yinelenen kayıtları filtreler ve malzeme adlarını
standartlaştırır. Çıktı: data/processed/recipes_clean.csv

Kullanım:
    python preprocessing/clean_data.py
    python preprocessing/clean_data.py --input data/raw/turkish_recipes.csv --output data/processed/recipes_clean.csv
"""

import argparse
import os
import re

import pandas as pd

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VARSAYILAN_GIRDI = os.path.join(PROJE_KOKU, "data", "raw", "sample_recipes.csv")
VARSAYILAN_CIKTI = os.path.join(PROJE_KOKU, "data", "processed", "recipes_clean.csv")

# Veri setlerinde sütun adları farklı olabilir; hepsini ortak adlara eşliyoruz.
SUTUN_ESLESTIRME = {
    "title": "name", "name": "name", "baslik": "name", "yemek_adi": "name",
    "ingredients": "ingredients", "malzemeler": "ingredients",
    "instructions": "instructions", "directions": "instructions",
    "tarif": "instructions", "hazirlanis": "instructions",
    "category": "category", "kategori": "category",
}
KULLANILACAK_SUTUNLAR = ["name", "category", "ingredients", "instructions"]

# Miktar ve ölçü birimleri (malzeme adından temizlenecek)
BIRIMLER = [
    "su bardağı", "çay bardağı", "yemek kaşığı", "tatlı kaşığı", "çay kaşığı",
    "kahve fincanı", "paket", "adet", "dilim", "diş", "dal", "demet", "tutam",
    "litre", "lt", "ml", "kg", "gr", "gram", "avuç", "kase", "bardak", "kaşık",
    "buçuk", "yarım", "çeyrek", "bir", "iki", "üç", "dört", "beş",
]
BIRIM_DESENI = re.compile(
    r"\b(" + "|".join(sorted(map(re.escape, BIRIMLER), key=len, reverse=True)) + r")\b"
)

# Farklı yazımları tek bir standart ada çeviren sözlük
ESANLAMLILAR = {
    "sıvıyağ": "sıvı yağ", "kızartmalık sıvı yağ": "sıvı yağ", "yağ": "sıvı yağ",
    "zeytin yağı": "zeytinyağı", "kuru soğan": "soğan", "domatesi": "domates",
    "domatesler": "domates", "kırmızı mercimek": "mercimek", "ince bulgur": "bulgur",
    "tavuk göğsü": "tavuk", "kaşar peyniri": "kaşar", "kuru nane": "nane",
    "kuru maya": "maya", "ılık su": "su", "sıcak su": "su", "tavuk suyu": "su",
    "karabiber": "karabiber", "pul biber": "pul biber", "sivri biber": "biber",
    "beyaz peynir": "peynir", "pirinç unu": "un", "galeta unu": "galeta unu",
}

# Malzeme olarak sayılmayacak ifadeler
GEREKSIZ_IFADELER = {"", "için", "ve", "şerbet için şeker ve su"}


def turkce_kucuk_harf(metin: str) -> str:
    """Python'un lower() fonksiyonu 'I' ve 'İ' harflerini yanlış çevirir."""
    return metin.replace("I", "ı").replace("İ", "i").lower()


def malzeme_adini_temizle(ham: str) -> str:
    """'2 adet Kuru Soğan' -> 'soğan'"""
    m = turkce_kucuk_harf(ham)
    m = re.sub(r"\(.*?\)", " ", m)            # parantez içlerini at
    m = re.sub(r"[\d.,/½¼¾]+", " ", m)        # sayıları at
    m = BIRIM_DESENI.sub(" ", m)               # birimleri at
    m = re.sub(r"[^a-zçğıöşü\s]", " ", m)      # noktalama işaretlerini at
    m = re.sub(r"\s+", " ", m).strip()
    return ESANLAMLILAR.get(m, m)


def malzeme_listesi_cikar(malzeme_metni: str) -> list:
    """Virgül / satır sonu ile ayrılmış metinden benzersiz malzeme listesi üretir."""
    if not isinstance(malzeme_metni, str):
        return []
    parcalar = re.split(r"[,\n;]", malzeme_metni)
    sonuc = []
    for p in parcalar:
        ad = malzeme_adini_temizle(p)
        if ad not in GEREKSIZ_IFADELER and ad not in sonuc:
            sonuc.append(ad)
    return sonuc


def veriyi_oku(yol: str) -> pd.DataFrame:
    if yol.endswith(".json"):
        df = pd.read_json(yol)
    elif yol.endswith(".jsonl"):
        df = pd.read_json(yol, lines=True)
    else:
        df = pd.read_csv(yol)
    print(f"[1] Veri okundu: {len(df)} kayıt, sütunlar: {list(df.columns)}")
    return df


def sutunlari_duzenle(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={c: SUTUN_ESLESTIRME.get(turkce_kucuk_harf(c), c) for c in df.columns})
    if "category" not in df.columns:
        df["category"] = "Diğer"
    eksik = [s for s in KULLANILACAK_SUTUNLAR if s not in df.columns]
    if eksik:
        raise ValueError(f"Gerekli sütunlar bulunamadı: {eksik}")
    atilan = [c for c in df.columns if c not in KULLANILACAK_SUTUNLAR]
    print(f"[2] Gereksiz sütunlar atıldı: {atilan}")
    return df[KULLANILACAK_SUTUNLAR].copy()


def eksikleri_temizle(df: pd.DataFrame) -> pd.DataFrame:
    once = len(df)
    for s in ["name", "ingredients", "instructions"]:
        df[s] = df[s].astype("string").str.strip()
    df = df.dropna(subset=["name", "ingredients", "instructions"])
    df = df[(df["name"] != "") & (df["ingredients"] != "") & (df["instructions"] != "")]
    df["category"] = df["category"].fillna("Diğer").astype(str).str.strip()
    print(f"[3] Eksik kayıtlar silindi: {once - len(df)} kayıt")
    return df


def yinelenenleri_temizle(df: pd.DataFrame) -> pd.DataFrame:
    once = len(df)
    anahtar = df["name"].map(turkce_kucuk_harf) + "|" + df["ingredients"].map(turkce_kucuk_harf)
    df = df[~anahtar.duplicated()]
    print(f"[4] Yinelenen kayıtlar silindi: {once - len(df)} kayıt")
    return df


def malzemeleri_standartlastir(df: pd.DataFrame) -> pd.DataFrame:
    df["ingredient_list"] = df["ingredients"].map(malzeme_listesi_cikar)
    once = len(df)
    df = df[df["ingredient_list"].map(len) >= 2]   # 2'den az malzemeli tarifler hatalı sayılır
    print(f"[5] Malzemeler standartlaştırıldı, hatalı tarif silindi: {once - len(df)}")
    df["ingredients_clean"] = df["ingredient_list"].map(lambda l: "|".join(l))
    return df


def kaydet(df: pd.DataFrame, yol: str) -> pd.DataFrame:
    df = df.reset_index(drop=True)
    df.insert(0, "id", range(1, len(df) + 1))
    cikti = df[["id", "name", "category", "ingredients", "ingredients_clean", "instructions"]]
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    cikti.to_csv(yol, index=False, encoding="utf-8")
    print(f"[6] Temiz veri kaydedildi: {yol} ({len(cikti)} tarif)")
    return cikti


def ozet_yazdir(df: pd.DataFrame) -> None:
    tum = df["ingredients_clean"].str.split("|").explode()
    print("\n--- ÖZET ---")
    print("Kategori dağılımı:\n", df["category"].value_counts().to_string())
    print(f"Farklı malzeme sayısı: {tum.nunique()}")
    print("En sık 10 malzeme:\n", tum.value_counts().head(10).to_string())


def main():
    ap = argparse.ArgumentParser(description="Turkish Recipe Corpus ön işleme")
    ap.add_argument("--input", default=VARSAYILAN_GIRDI)
    ap.add_argument("--output", default=VARSAYILAN_CIKTI)
    args = ap.parse_args()

    df = veriyi_oku(args.input)
    df = sutunlari_duzenle(df)
    df = eksikleri_temizle(df)
    df = yinelenenleri_temizle(df)
    df = malzemeleri_standartlastir(df)
    df = kaydet(df, args.output)
    ozet_yazdir(df)


if __name__ == "__main__":
    main()
