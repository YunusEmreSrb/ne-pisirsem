"""
Ne Pişirsem? - KNN Tabanlı Tarif Öneri Modeli
Sorumlu: Yunus Emre Sarıbacak

Tariflerin malzeme listeleri MultiLabelBinarizer ile 0/1 vektörlerine
dönüştürülür. Kullanıcının seçtiği malzemeler de aynı uzaya taşınır ve
Scikit-learn NearestNeighbors (KNN, kosinüs benzerliği) ile en yakın tarifler bulunur.

Kullanım:
    python ml/recommender.py                      # modeli eğit + örnek test
    python ml/recommender.py yumurta domates biber  # kendi malzemelerinle dene
"""

import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import MultiLabelBinarizer

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERI_YOLU = os.path.join(PROJE_KOKU, "data", "processed", "recipes_clean.csv")
MODEL_YOLU = os.path.join(PROJE_KOKU, "ml", "model", "knn_model.joblib")

# Her evde olduğu varsayılan malzemeler: eksik listesinde gösterilmez, benzerliği etkilemez.
TEMEL_MALZEMELER = {"tuz", "su", "karabiber"}


class TarifOnerici:
    def __init__(self, n_komsu: int = 10):
        self.n_komsu = n_komsu
        self.mlb = MultiLabelBinarizer()
        self.knn = None
        self.tarifler = None

    @staticmethod
    def _temizle(malzemeler):
        return [m.strip().lower() for m in malzemeler if m and m.strip().lower() not in TEMEL_MALZEMELER]

    def egit(self, df: pd.DataFrame):
        self.tarifler = df.reset_index(drop=True)
        listeler = self.tarifler["ingredients_clean"].str.split("|").map(self._temizle)
        self.tarifler["malzeme_seti"] = listeler.map(set)
        X = self.mlb.fit_transform(listeler)
        self.knn = NearestNeighbors(
            n_neighbors=min(self.n_komsu, len(self.tarifler)), metric="cosine", algorithm="brute"
        )
        self.knn.fit(X)
        print(f"Model eğitildi: {X.shape[0]} tarif x {X.shape[1]} malzeme özelliği")
        return self

    @property
    def malzeme_listesi(self):
        return list(self.mlb.classes_)

    def vektore_cevir(self, malzemeler):
        bilinen = [m for m in self._temizle(malzemeler) if m in set(self.mlb.classes_)]
        return self.mlb.transform([bilinen])

    def oner(self, malzemeler, k: int = 5):
        """Seçilen malzemelere en yakın k tarifi benzerliğe göre sıralı döndürür."""
        kullanici = set(self._temizle(malzemeler))
        vektor = self.vektore_cevir(malzemeler)
        if vektor.sum() == 0:
            return []
        n = min(self.n_komsu, len(self.tarifler))
        mesafeler, indeksler = self.knn.kneighbors(vektor, n_neighbors=n)

        sonuclar = []
        for mesafe, i in zip(mesafeler[0], indeksler[0]):
            tarif = self.tarifler.iloc[i]
            gereken = tarif["malzeme_seti"]
            eslesen = sorted(gereken & kullanici)
            if not eslesen:
                continue
            eksik = sorted(gereken - kullanici)
            sonuclar.append({
                "id": int(tarif["id"]),
                "name": tarif["name"],
                "category": tarif["category"],
                "similarity": round(float(1 - mesafe), 3),
                "match_ratio": round(len(eslesen) / len(gereken), 3),
                "matched": eslesen,
                "missing": eksik,
            })
        # Önce benzerlik, eşitlikte daha az eksik malzemesi olan öne
        sonuclar.sort(key=lambda r: (-r["similarity"], len(r["missing"])))
        return sonuclar[:k]

    def kaydet(self, yol: str = MODEL_YOLU):
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        joblib.dump(self, yol)
        print(f"Model kaydedildi: {yol}")

    @staticmethod
    def yukle(yol: str = MODEL_YOLU) -> "TarifOnerici":
        return joblib.load(yol)


def sonuclari_yazdir(malzemeler, sonuclar):
    print(f"\nSeçilen malzemeler: {', '.join(malzemeler)}")
    for s in sonuclar:
        eksik = ", ".join(s["missing"]) or "yok"
        print(f"  {s['similarity']:.2f}  {s['name']:<28} eksik: {eksik}")


if __name__ == "__main__":
    df = pd.read_csv(VERI_YOLU)
    model = TarifOnerici(n_komsu=10).egit(df)
    model.kaydet()

    if len(sys.argv) > 1:
        ornekler = [sys.argv[1:]]
    else:
        ornekler = [
            ["yumurta", "domates", "biber"],
            ["mercimek", "soğan", "havuç"],
            ["kıyma", "patates", "soğan"],
            ["süt", "şeker", "pirinç"],
        ]
    for girdi in ornekler:
        sonuclari_yazdir(girdi, model.oner(girdi, k=3))
