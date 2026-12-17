"""
Ne Pişirsem? - Kategori Tahmin Modeli (2. makine öğrenmesi modeli, denetimli sınıflandırma)
Sorumlu: Kasım Can Yıldırım

Bir tarifin kategorisini (Çorba, Tatlı, Et Yemekleri…) malzemelerinden ve adından tahmin eder.
  • Özellikler : malzemeler (TF-IDF, her malzeme bir özellik) + yemek adı (karakter 3-5 gram TF-IDF)
  • Modeller   : Naive Bayes, Logistic Regression, Random Forest → karşılaştırılır
  • Değerlendirme: %80 eğitim / %20 test (katmanlı), doğruluk, makro F1, karışıklık matrisi;
                 temel çizgi olarak clean_data.py'deki kelime kuralları
  • Uygulama   : Veri setinde kategorisi "diğer" olan ~20 bin tarif en iyi modelle sınıflandırılır
                 (model yeterince eminse) ve data/processed/recipes_clean.csv.gz güncellenir.

Kullanım:
    python ml/category_model.py                  # eğit, karşılaştır, raporla, "diğer"leri sınıflandır
    python ml/category_model.py --uygulama       # sadece eğit ve raporla, veriyi değiştirme
Sonra veritabanını güncelle:
    python preprocessing/import_to_sqlite.py --reset

Çıktılar: ml/kategori_sonuclari.md, ml/grafikler/kategori_*.png, ml/model/kategori_model.joblib
"""

import argparse
import contextlib
import io
import os
import sys
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline

ML_DIZINI = os.path.dirname(os.path.abspath(__file__))
PROJE_KOKU = os.path.dirname(ML_DIZINI)
sys.path.insert(0, os.path.join(PROJE_KOKU, "preprocessing"))
from clean_data import kategori_tahmin_et, turkce_kucuk_harf  # noqa: E402

VERI_YOLU = os.path.join(PROJE_KOKU, "data", "processed", "recipes_clean.csv.gz")
MODEL_YOLU = os.path.join(ML_DIZINI, "model", "kategori_model.joblib")
RAPOR_YOLU = os.path.join(ML_DIZINI, "kategori_sonuclari.md")
GRAFIK_DIZINI = os.path.join(ML_DIZINI, "grafikler")

GUVEN_ESIGI = 0.5        # model bu olasılıktan az eminse kural tahmini korunur
EN_AZ_ORNEK = 5          # bundan az örneği olan kategoriler eğitime alınmaz
TOHUM = 42


# ---------------------------------------------------------------------------
# Özellikler ve modeller
# ---------------------------------------------------------------------------

def _malzeme_ayir(metin):
    return [m for m in str(metin).split("|") if m]


def _ad_onisle(metin):
    return turkce_kucuk_harf(metin)


def ozellik_cikarici(ad_kullan: bool = True) -> ColumnTransformer:
    parcalar = [("malzeme", TfidfVectorizer(tokenizer=_malzeme_ayir, lowercase=False, token_pattern=None,
                                            sublinear_tf=True), "ingredients_clean")]
    if ad_kullan:
        parcalar.append(("ad", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2,
                                               max_features=30000, preprocessor=_ad_onisle,
                                               sublinear_tf=True), "name"))
    return ColumnTransformer(parcalar)


def modeller(rf_agac: int = 150) -> dict:
    return {
        "Naive Bayes": ComplementNB(alpha=0.3),
        "Logistic Regression": LogisticRegression(max_iter=2000, alpha=0.2, class_weight="balanced"),  # alpha = 1/C (C=5)
        "Random Forest": RandomForestClassifier(n_estimators=rf_agac, class_weight="balanced_subsample",
                                                min_samples_leaf=2, n_jobs=-1, random_state=TOHUM),
    }


def boru_hatti(model, ad_kullan: bool = True) -> Pipeline:
    return Pipeline([("ozellik", ozellik_cikarici(ad_kullan)), ("model", model)])


# ---------------------------------------------------------------------------
# Veri
# ---------------------------------------------------------------------------

def egitim_verisi(df: pd.DataFrame) -> pd.DataFrame:
    """Sadece kategorisi veri setinde gerçekten bulunan tarifler (etiketli veri)."""
    kaynak = df["category_source"] if "category_source" in df.columns else pd.Series("veri", index=df.index)
    etiketli = df[(kaynak == "veri") & (df["category"] != "Diğer")].copy()
    sayilar = etiketli["category"].value_counts()
    az = sayilar[sayilar < EN_AZ_ORNEK].index
    if len(az):
        print(f"Az örnekli kategoriler eğitime alınmadı: {list(az)}")
    return etiketli[~etiketli["category"].isin(az)]


def bol(etiketli: pd.DataFrame, test_orani: float = 0.2):
    katman = etiketli["category"] if etiketli["category"].value_counts().min() >= 2 else None
    return train_test_split(etiketli, test_size=test_orani, random_state=TOHUM, stratify=katman)


# ---------------------------------------------------------------------------
# Karşılaştırma
# ---------------------------------------------------------------------------

def karsilastir(egitim: pd.DataFrame, test: pd.DataFrame, rf_agac: int = 150):
    """Üç modeli eğitip test kümesinde ölçer. (sonuç tablosu, eğitilmiş boru hatları) döndürür."""
    satirlar, egitilmis = [], {}
    X_eg, y_eg = egitim[["name", "ingredients_clean"]], egitim["category"]
    X_te, y_te = test[["name", "ingredients_clean"]], test["category"]

    # Temel çizgi: clean_data.py'deki kelime kuralları (sadece yemek adına bakar)
    kural = test["name"].map(kategori_tahmin_et)
    satirlar.append({"model": "Kelime kuralları (temel çizgi)", "özellikler": "yemek adı",
                     "doğruluk": accuracy_score(y_te, kural),
                     "makro F1": f1_score(y_te, kural, average="macro", zero_division=0),
                     "ağırlıklı F1": f1_score(y_te, kural, average="weighted", zero_division=0),
                     "eğitim süresi (sn)": 0.0})

    for ad, model in modeller(rf_agac).items():
        bh = boru_hatti(model)
        bas = time.time()
        bh.fit(X_eg, y_eg)
        sure = time.time() - bas
        tahmin = bh.predict(X_te)
        egitilmis[ad] = bh
        satirlar.append({"model": ad, "özellikler": "malzeme + ad",
                         "doğruluk": accuracy_score(y_te, tahmin),
                         "makro F1": f1_score(y_te, tahmin, average="macro", zero_division=0),
                         "ağırlıklı F1": f1_score(y_te, tahmin, average="weighted", zero_division=0),
                         "eğitim süresi (sn)": sure})
        print(f"  {ad:<22} doğruluk={satirlar[-1]['doğruluk']:.3f}  makro F1={satirlar[-1]['makro F1']:.3f}"
              f"  ({sure:.1f} sn)")

    tablo = pd.DataFrame(satirlar)
    en_iyi = tablo.iloc[1:].sort_values("makro F1", ascending=False)["model"].iloc[0]

    # Ablasyon: en iyi model sadece malzemelerle ne kadar başarılı?
    bh = boru_hatti(modeller(rf_agac)[en_iyi], ad_kullan=False)
    bas = time.time()
    bh.fit(X_eg, y_eg)
    sure = time.time() - bas
    tahmin = bh.predict(X_te)
    tablo.loc[len(tablo)] = {"model": f"{en_iyi}", "özellikler": "sadece malzeme",
                             "doğruluk": accuracy_score(y_te, tahmin),
                             "makro F1": f1_score(y_te, tahmin, average="macro", zero_division=0),
                             "ağırlıklı F1": f1_score(y_te, tahmin, average="weighted", zero_division=0),
                             "eğitim süresi (sn)": sure}
    return tablo, egitilmis, en_iyi


# ---------------------------------------------------------------------------
# Grafikler ve rapor
# ---------------------------------------------------------------------------

def grafikleri_ciz(tablo: pd.DataFrame, y_gercek, y_tahmin, siniflar, en_iyi: str):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib yüklü değil, grafikler atlandı (pip install matplotlib)")
        return []
    os.makedirs(GRAFIK_DIZINI, exist_ok=True)
    dosyalar = []

    # 1) Model karşılaştırma
    t = tablo.copy()
    t["etiket"] = t["model"] + "\n(" + t["özellikler"] + ")"
    fig, ax = plt.subplots(figsize=(10, 4.8))
    x = np.arange(len(t))
    ax.bar(x - 0.2, t["doğruluk"], 0.4, label="Doğruluk", color="#d9480f")
    ax.bar(x + 0.2, t["makro F1"], 0.4, label="Makro F1", color="#2f9e44")
    for i, (d, f) in enumerate(zip(t["doğruluk"], t["makro F1"])):
        ax.text(i - 0.2, d + 0.01, f"{d:.2f}", ha="center", fontsize=8)
        ax.text(i + 0.2, f + 0.01, f"{f:.2f}", ha="center", fontsize=8)
    ax.set_xticks(x, t["etiket"], fontsize=8)
    ax.set_ylim(0, 1.2)
    ax.set_title("Kategori tahmini: model karşılaştırması (test kümesi)")
    ax.legend(loc="upper left", ncol=2)
    fig.tight_layout()
    yol = os.path.join(GRAFIK_DIZINI, "kategori_model_karsilastirma.png")
    fig.savefig(yol, dpi=130)
    plt.close(fig)
    dosyalar.append(yol)

    # 2) Karışıklık matrisi (satır bazında normalize)
    cm = confusion_matrix(y_gercek, y_tahmin, labels=siniflar, normalize="true")
    fig, ax = plt.subplots(figsize=(9, 7.5))
    im = ax.imshow(cm, cmap="Oranges", vmin=0, vmax=1)
    ax.set_xticks(range(len(siniflar)), siniflar, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(siniflar)), siniflar, fontsize=8)
    for i in range(len(siniflar)):
        for j in range(len(siniflar)):
            if cm[i, j] >= 0.01:
                ax.text(j, i, f"{cm[i, j]:.2f}", ha="center", va="center", fontsize=7,
                        color="white" if cm[i, j] > 0.6 else "black")
    ax.set_xlabel("Tahmin edilen kategori")
    ax.set_ylabel("Gerçek kategori")
    ax.set_title(f"Karışıklık matrisi – {en_iyi} (satır oranları)")
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    yol = os.path.join(GRAFIK_DIZINI, "kategori_karisiklik_matrisi.png")
    fig.savefig(yol, dpi=130)
    plt.close(fig)
    dosyalar.append(yol)
    return dosyalar


def _tablo_md(df: pd.DataFrame) -> str:
    try:
        return df.to_markdown(index=False, floatfmt=".3f")
    except ImportError:                                     # tabulate yoksa
        return "```\n" + df.round(3).to_string(index=False) + "\n```"


def rapor_yaz(tablo, en_iyi, rapor_metni, n_egitim, n_test, uygulama_ozeti):
    with open(RAPOR_YOLU, "w", encoding="utf-8") as f:
        f.write("# Kategori Tahmin Modeli – Sonuçlar\n\n")
        f.write(f"Etiketli veri: {n_egitim + n_test} tarif → {n_egitim} eğitim / {n_test} test "
                "(%80/%20, kategorilere göre katmanlı). Kategorisi veri setinde \"diğer\" olan tarifler "
                "eğitime alınmadı.\n\n")
        f.write("## Model karşılaştırması\n\n")
        f.write(_tablo_md(tablo) + "\n\n")
        f.write(f"**Seçilen model:** {en_iyi} (en yüksek makro F1).\n\n")
        f.write("![Model karşılaştırması](grafikler/kategori_model_karsilastirma.png)\n\n")
        f.write(f"## {en_iyi} – kategori bazında sonuçlar\n\n```\n{rapor_metni}\n```\n\n")
        f.write("![Karışıklık matrisi](grafikler/kategori_karisiklik_matrisi.png)\n\n")
        if uygulama_ozeti:
            f.write("## \"Diğer\" tariflerin sınıflandırılması\n\n" + uygulama_ozeti + "\n")
    print(f"Rapor yazıldı: {RAPOR_YOLU}")


# ---------------------------------------------------------------------------
# "Diğer" tariflere uygulama
# ---------------------------------------------------------------------------

def digerleri_siniflandir(df: pd.DataFrame, model: Pipeline, esik: float = GUVEN_ESIGI):
    """Kategorisi veri setinde olmayan tarifleri modelle sınıflandırır. (yeni df, özet metin)"""
    df = df.copy()
    if "category_source" not in df.columns:
        df["category_source"] = "veri"
    hedef = df["category_source"] != "veri"
    if not hedef.any():
        return df, ""
    X = df.loc[hedef, ["name", "ingredients_clean"]]
    olasilik = model.predict_proba(X)
    tahmin = model.classes_[olasilik.argmax(axis=1)]
    guven = olasilik.max(axis=1)
    emin = guven >= esik

    indeks = df.index[hedef]
    df.loc[indeks[emin], "category"] = tahmin[emin]
    df.loc[indeks[emin], "category_source"] = "model"
    # Emin olunmayanlarda kelime kuralının tahmini kalır
    df.loc[indeks[~emin], "category"] = df.loc[indeks[~emin], "name"].map(kategori_tahmin_et)
    df.loc[indeks[~emin], "category_source"] = "kural"

    dagilim = pd.Series(tahmin[emin]).value_counts()
    ozet = (f"Kategorisi olmayan {int(hedef.sum())} tariften {int(emin.sum())} tanesi modelle "
            f"sınıflandırıldı (güven ≥ {esik}); {int((~emin).sum())} tanesinde kelime kuralları kullanıldı.\n\n"
            "Modelin atadığı kategoriler:\n\n```\n" + dagilim.to_string() + "\n```\n")
    return df, ozet


def kaydet_csv(df: pd.DataFrame, yol: str):
    sikistirma = {"method": "gzip", "mtime": 0} if yol.endswith(".gz") else None
    df.to_csv(yol, index=False, encoding="utf-8", compression=sikistirma)


# ---------------------------------------------------------------------------

def calistir(veri_yolu: str = VERI_YOLU, uygula: bool = True, rf_agac: int = 150, sessiz: bool = False):
    cikti = io.StringIO() if sessiz else None
    with (contextlib.redirect_stdout(cikti) if sessiz else contextlib.nullcontext()):
        df = pd.read_csv(veri_yolu)
        etiketli = egitim_verisi(df)
        egitim, test = bol(etiketli)
        print(f"Etiketli {len(etiketli)} tarif: {len(egitim)} eğitim / {len(test)} test, "
              f"{etiketli['category'].nunique()} kategori\nModeller eğitiliyor…")
        tablo, egitilmis, en_iyi = karsilastir(egitim, test, rf_agac)
        print("\n" + tablo.round(3).to_string(index=False))
        print(f"\nSeçilen model: {en_iyi}")

        model = egitilmis[en_iyi]
        y_tahmin = model.predict(test[["name", "ingredients_clean"]])
        siniflar = sorted(etiketli["category"].unique())
        rapor_metni = classification_report(test["category"], y_tahmin, labels=siniflar, zero_division=0)
        grafikleri_ciz(tablo, test["category"], y_tahmin, siniflar, en_iyi)

        # Son model tüm etiketli veriyle yeniden eğitilir ve kaydedilir
        son_model = boru_hatti(modeller(rf_agac)[en_iyi]).fit(etiketli[["name", "ingredients_clean"]],
                                                                etiketli["category"])
        os.makedirs(os.path.dirname(MODEL_YOLU), exist_ok=True)
        joblib.dump({"model": son_model, "ad": en_iyi, "siniflar": siniflar}, MODEL_YOLU, compress=3)

        ozet = ""
        if uygula:
            df, ozet = digerleri_siniflandir(df, son_model)
            if ozet:
                kaydet_csv(df, veri_yolu)
                print("\n" + ozet)
                print(f"Veri güncellendi: {veri_yolu}\nVeritabanını güncellemek için: "
                      "python preprocessing/import_to_sqlite.py --reset")
        rapor_yaz(tablo, en_iyi, rapor_metni, len(egitim), len(test), ozet)
    return tablo, en_iyi, df


def tahmin_et(ad: str, malzemeler: list, yol: str = MODEL_YOLU):
    """Kaydedilmiş modelle tek bir tarifin kategorisini tahmin eder: [(kategori, olasılık), …]"""
    veri = joblib.load(yol)
    X = pd.DataFrame({"name": [ad], "ingredients_clean": ["|".join(malzemeler)]})
    olasilik = veri["model"].predict_proba(X)[0]
    sira = np.argsort(olasilik)[::-1][:3]
    return [(veri["model"].classes_[i], round(float(olasilik[i]), 3)) for i in sira]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Kategori tahmin modeli")
    ap.add_argument("--veri", default=VERI_YOLU)
    ap.add_argument("--uygulama", action="store_true",
                    help="Sadece eğit ve raporla; 'diğer' tarifleri sınıflandırıp veriyi değiştirme")
    ap.add_argument("--rf-agac", type=int, default=150, help="Random Forest ağaç sayısı")
    args = ap.parse_args()
    calistir(args.veri, uygula=not args.uygulama, rf_agac=args.rf_agac)
