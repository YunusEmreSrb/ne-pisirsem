"""
Ne Pişirsem? - KNN Tabanlı Tarif Öneri Modeli
Sorumlu: Yunus Emre Sarıbacak

Tariflerin malzeme listeleri MultiLabelBinarizer ile vektörlere dönüştürülür
(74 bin tarif için bellek dostu seyrek / sparse matris). İki ağırlıklandırma vardır:
  • ikili : tarifte geçen her malzeme 1, geçmeyen 0
  • tfidf : "un, şeker" gibi her tarifte geçen malzemeler az, "safran" gibi ayırt edici
            malzemeler çok ağırlık alır (TfidfTransformer)
Kullanıcının seçtiği malzemeler aynı uzaya taşınır ve Scikit-learn NearestNeighbors (KNN)
ile en yakın tarifler bulunur. En iyi ayarlar ml/evaluate.py ile seçilip
ml/en_iyi_ayarlar.json dosyasına yazılır; uygulama bu ayarları kullanır.

Ek özellikler:
  • benzer_tarifler(id)          : bir tarife en çok benzeyen tarifler (tarif-tarif KNN)
  • bir_malzeme_daha(seçilen)    : "X alırsan N tarif daha yapabilirsin" önerisi
  • yapilabilir_tarifler(seçilen): elindekilerle eksiksiz yapılabilen tüm tarifler (sayfa sayfa)

Kullanım:
    python ml/recommender.py                          # modeli eğit, kaydet, örneklerle test et
    python ml/recommender.py yumurta domates biber    # kendi malzemelerinle dene
"""

import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import MultiLabelBinarizer

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERI_YOLU = os.path.join(PROJE_KOKU, "data", "processed", "recipes_clean.csv.gz")
MODEL_YOLU = os.path.join(PROJE_KOKU, "ml", "model", "knn_model.joblib")
AYAR_YOLU = os.path.join(PROJE_KOKU, "ml", "en_iyi_ayarlar.json")

# Her evde olduğu varsayılan malzemeler: eksik listesinde gösterilmez, benzerliği etkilemez.
TEMEL_MALZEMELER = {"tuz", "su", "karabiber"}

# ml/en_iyi_ayarlar.json yoksa kullanılan varsayılanlar
VARSAYILAN_AYARLAR = {"metrik": "cosine", "agirlik": "ikili", "n_komsu": 20}
JACCARD_EN_FAZLA = 20000     # jaccard yoğun matris ister; daha büyük veride cosine kullanılır

# Kullanıcı "2 adet Domatesi" yazsa bile veri setindeki "domates" ile eşleşsin diye
# Kasım Can'ın ön işleme fonksiyonu kullanılır; bulunamazsa basit temizleme yapılır.
try:
    sys.path.insert(0, os.path.join(PROJE_KOKU, "preprocessing"))
    from clean_data import malzeme_adini_temizle as _malzeme_temizle
except ImportError:                                   # pragma: no cover
    def _malzeme_temizle(m):
        return m.replace("I", "ı").replace("İ", "i").lower().strip()


class TarifOnerici:
    def __init__(self, n_komsu: int = 20, metrik: str = "cosine", agirlik: str = "ikili"):
        if metrik not in ("cosine", "jaccard"):
            raise ValueError("metrik 'cosine' veya 'jaccard' olmalıdır")
        if agirlik not in ("ikili", "tfidf"):
            raise ValueError("agirlik 'ikili' veya 'tfidf' olmalıdır")
        if metrik == "jaccard" and agirlik == "tfidf":
            raise ValueError("jaccard sadece ikili (0/1) vektörlerle kullanılabilir")
        self.n_komsu = n_komsu
        self.metrik = metrik
        self.agirlik = agirlik
        self.mlb = MultiLabelBinarizer(sparse_output=True)
        self.tfidf = None
        self.X_ikili = None         # tarif × malzeme 0/1 seyrek matris (eksik malzeme hesapları için)
        self.X = None               # KNN'in kullandığı (ağırlıklandırılmış) matris
        self.knn = None
        self.kategori_knn = {}      # kategori → (o kategoriye ait KNN modeli, satır numaraları)
        self.tarifler = None
        self.id_satir = {}          # tarif id → satır numarası

    @property
    def ayarlar(self):
        return {"metrik": self.metrik, "agirlik": self.agirlik, "n_komsu": self.n_komsu}

    # ---------- Hazırlık ----------
    @staticmethod
    def normalize(malzemeler):
        sonuc = []
        for m in malzemeler or []:
            ad = _malzeme_temizle(str(m))
            if ad and ad not in TEMEL_MALZEMELER and ad not in sonuc:
                sonuc.append(ad)
        return sonuc

    def _model_uzayi(self, X_ikili):
        """0/1 matrisi KNN'in kullandığı uzaya çevirir."""
        if self.metrik == "jaccard":
            return X_ikili.toarray().astype(bool)
        X = X_ikili.astype("float32")
        return self.tfidf.transform(X).astype("float32") if self.agirlik == "tfidf" else X

    def _knn_kur(self, X):
        knn = NearestNeighbors(n_neighbors=min(self.n_komsu, X.shape[0]),
                               metric=self.metrik, algorithm="brute")
        return knn.fit(X)

    def egit(self, df: pd.DataFrame):
        if self.metrik == "jaccard" and len(df) > JACCARD_EN_FAZLA:
            raise ValueError("jaccard metriği yoğun matris gerektirir; 20 binden fazla tarifte cosine kullanın")
        self.tarifler = df[["id", "name", "category", "ingredients_clean"]].reset_index(drop=True).copy()
        listeler = self.tarifler["ingredients_clean"].str.split("|").map(
            lambda l: [m for m in l if m and m not in TEMEL_MALZEMELER])
        self.tarifler["malzeme_seti"] = pd.Series([set(l) for l in listeler], index=self.tarifler.index, dtype=object)
        self.id_satir = {int(i): n for n, i in enumerate(self.tarifler["id"])}

        self.X_ikili = sparse.csr_matrix(self.mlb.fit_transform(listeler), dtype=np.float32)
        if self.agirlik == "tfidf":
            self.tfidf = TfidfTransformer(norm="l2", smooth_idf=True).fit(self.X_ikili)
        self.X = self._model_uzayi(self.X_ikili)
        self.knn = self._knn_kur(self.X)
        # Kategoriye göre öneri için her kategoriye ayrı KNN (küçük kategorilerde de sonuç çıksın)
        self.kategori_knn = {}
        for kategori, satirlar in self.tarifler.groupby("category").indices.items():
            self.kategori_knn[kategori] = (self._knn_kur(self.X[satirlar]), satirlar)
        print(f"Model eğitildi: {self.X.shape[0]} tarif x {self.X.shape[1]} malzeme özelliği "
              f"(metrik={self.metrik}, ağırlık={self.agirlik}, k={self.n_komsu})")
        return self

    @property
    def malzeme_listesi(self):
        return list(self.mlb.classes_)

    def _ikili_vektor(self, malzemeler):
        bilinenler = set(self.mlb.classes_)
        secim = [m for m in self.normalize(malzemeler) if m in bilinenler]
        return sparse.csr_matrix(self.mlb.transform([secim]), dtype=np.float32)

    def vektore_cevir(self, malzemeler):
        return self._model_uzayi(self._ikili_vektor(malzemeler))

    def _tarif_ozeti(self, satir, benzerlik, kullanici=None):
        tarif = self.tarifler.iloc[satir]
        sonuc = {"id": int(tarif["id"]), "name": tarif["name"], "category": tarif["category"],
                 "similarity": round(float(benzerlik), 3)}
        if kullanici is not None:
            gereken = tarif["malzeme_seti"]
            sonuc.update({
                "match_ratio": round(len(gereken & kullanici) / max(len(gereken), 1), 3),
                "matched": sorted(gereken & kullanici),
                "missing": sorted(gereken - kullanici),
                # Puanlamaya katılmayan, evde var sayılan malzemeler (kartta ayrı satırda gösterilir)
                "basic": sorted(TEMEL_MALZEMELER.intersection(tarif["ingredients_clean"].split("|"))),
            })
        return sonuc

    # ---------- 1) Malzemelere göre öneri ----------
    def oner(self, malzemeler, k: int = 5, kategori: str = ""):
        """Seçilen malzemelere en yakın k tarifi uygunluğa göre sıralı döndürür.
        kategori verilirse sadece o kategorideki tarifler önerilir."""
        kullanici = set(self.normalize(malzemeler))
        ikili = self._ikili_vektor(malzemeler)
        if ikili.sum() == 0:
            return []
        vektor = self._model_uzayi(ikili)
        if kategori:
            if kategori not in self.kategori_knn:
                return []
            knn, satirlar = self.kategori_knn[kategori]
        else:
            knn, satirlar = self.knn, None
        # "Daha fazla öneri" için k, varsayılan komşu sayısından büyük olabilir
        n = min(max(self.n_komsu, k + 10), knn.n_samples_fit_)
        mesafeler, indeksler = knn.kneighbors(vektor, n_neighbors=n)
        if satirlar is not None:                       # kategori içi sıra → tüm tablodaki sıra
            indeksler = satirlar[indeksler]

        sonuclar = []
        for mesafe, i in zip(mesafeler[0], indeksler[0]):
            ozet = self._tarif_ozeti(i, 1 - mesafe, kullanici)
            if ozet["matched"]:
                sonuclar.append(ozet)
        # Önce benzerlik, eşitlikte daha az eksik malzemesi olan öne
        sonuclar.sort(key=lambda r: (-r["similarity"], len(r["missing"])))
        return sonuclar[:k]

    # ---------- 2) Benzer tarifler ----------
    def benzer_tarifler(self, tarif_id: int, k: int = 6):
        """Bir tarife malzeme olarak en çok benzeyen k tarif (kendisi ve aynı adlılar hariç).
        Sadece aynı kategoriden öneri yapılır: tatlıya tatlı, çorbaya çorba.
        ("Diğer" kategorisindeki tarifler için tüm tariflere bakılır.)"""
        satir = self.id_satir.get(int(tarif_id))
        if satir is None:
            return None
        ad = self.tarifler.at[satir, "name"].lower()
        kategori = self.tarifler.at[satir, "category"]
        if kategori != "Diğer" and kategori in self.kategori_knn:
            knn, satirlar = self.kategori_knn[kategori]       # kategoriye özel KNN
        else:
            knn, satirlar = self.knn, None
        n = min(k * 3 + 1, knn.n_samples_fit_)
        mesafeler, indeksler = knn.kneighbors(self.X[satir:satir + 1], n_neighbors=n)
        if satirlar is not None:                             # kategori içi sıra → tüm tablodaki sıra
            indeksler = satirlar[indeksler]
        sonuclar, gorulen = [], {ad}
        for mesafe, i in zip(mesafeler[0], indeksler[0]):
            aday = self.tarifler.at[i, "name"].lower()
            if i == satir or aday in gorulen or mesafe >= 1:
                continue
            gorulen.add(aday)
            sonuclar.append(self._tarif_ozeti(i, 1 - mesafe))
            if len(sonuclar) == k:
                break
        return sonuclar

    # ---------- Eksik malzeme sayıları ----------
    def _eksik_sayilari(self, u):
        """Her tarif için (malzeme sayısı, kullanıcıda olan sayısı, eksik sayısı).
        Seyrek matris çarpımıyla 74 bin tarif için birkaç milisaniyede hesaplanır."""
        boyut = np.diff(self.X_ikili.indptr)
        sahip = np.asarray(self.X_ikili @ u.T.toarray()).ravel()
        return boyut, sahip, boyut - sahip

    # ---------- 3) Şu an yapılabilecek tarifler ----------
    def yapilabilir_tarifler(self, malzemeler, limit: int = 20, offset: int = 0):
        """Elindeki malzemelerle eksiksiz yapılabilecek tarifler (temel malzemeler hariç).
        Elindeki malzemelerden en çoğunu kullananlar önce gelir."""
        u = self._ikili_vektor(malzemeler)
        if u.sum() == 0:
            return {"total": 0, "recipes": []}
        boyut, sahip, eksik = self._eksik_sayilari(u)
        satirlar = np.where((eksik == 0) & (sahip >= 1))[0]
        sira = pd.DataFrame({"satir": satirlar, "sahip": sahip[satirlar],
                             "ad": self.tarifler["name"].values[satirlar]}) \
                 .sort_values(["sahip", "ad"], ascending=[False, True])["satir"].to_numpy()
        kullanici = set(self.normalize(malzemeler))
        tarifler = []
        for i in sira[offset:offset + limit]:
            t = self.tarifler.iloc[i]
            tarifler.append({"id": int(t["id"]), "name": t["name"], "category": t["category"],
                             "used": sorted(t["malzeme_seti"] & kullanici)})
        return {"total": int(len(satirlar)), "offset": offset, "recipes": tarifler}

    # ---------- 4) "Bir malzeme daha alsan…" ----------
    def bir_malzeme_daha(self, malzemeler, k: int = 5, ornek_sayisi: int = 3):
        """Kullanıcının elindekilere hangi tek malzeme eklenirse en çok tarifin yapılabilir
        hale geleceğini hesaplar.
          tam   : o malzeme alınınca eksiksiz yapılabilecek tarif sayısı
          yakın : o malzeme alınınca sadece 1 eksiği kalacak tarif sayısı"""
        u = self._ikili_vektor(malzemeler)
        sonuc = {"makeable_now": 0, "suggestions": []}
        if u.sum() == 0:
            return sonuc
        u_dizi = u.toarray().ravel()
        boyut, sahip, eksik_sayisi = self._eksik_sayilari(u)
        ilgili = sahip >= 1                                        # en az bir malzemesi elde olsun

        sonuc["makeable_now"] = int(((eksik_sayisi == 0) & ilgili).sum())
        V = self.X_ikili.shape[1]

        def eksik_sutunlar(satirlar):
            alt = self.X_ikili[satirlar].multiply(1 - u_dizi).tocsr()
            alt.eliminate_zeros()
            return alt

        satir1 = np.where((eksik_sayisi == 1) & ilgili)[0]
        satir2 = np.where((eksik_sayisi == 2) & ilgili)[0]
        e1 = eksik_sutunlar(satir1)
        tam = np.bincount(e1.indices, minlength=V)
        yakin = np.bincount(eksik_sutunlar(satir2).indices, minlength=V)

        puan = tam * 3 + yakin
        adaylar = [j for j in np.argsort(-puan) if puan[j] > 0][:k]
        e1_sutun = np.repeat(np.arange(len(satir1)), np.diff(e1.indptr))   # e1'deki her değerin satırı
        for j in adaylar:
            orneks = satir1[e1_sutun[e1.indices == j]][:ornek_sayisi]
            sonuc["suggestions"].append({
                "ingredient": self.mlb.classes_[j],
                "complete": int(tam[j]),
                "almost": int(yakin[j]),
                "examples": [{"id": int(self.tarifler.at[i, "id"]), "name": self.tarifler.at[i, "name"]}
                             for i in orneks],
            })
        return sonuc

    # ---------- Kaydetme / yükleme ----------
    def kaydet(self, yol: str = MODEL_YOLU):
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        joblib.dump(self.__dict__, yol, compress=3)
        print(f"Model kaydedildi: {yol}")

    @classmethod
    def yukle(cls, yol: str = MODEL_YOLU) -> "TarifOnerici":
        veri = joblib.load(yol)
        model = cls(n_komsu=veri["n_komsu"], metrik=veri["metrik"], agirlik=veri.get("agirlik", "ikili"))
        model.__dict__.update(veri)
        if model.X_ikili is None:                 # eski sürüm model dosyası
            raise ValueError("Eski model dosyası, yeniden eğitilmeli")
        return model


def en_iyi_ayarlar(veri_boyutu: int = 0, yol: str = AYAR_YOLU) -> dict:
    """ml/evaluate.py'nin seçtiği ayarlar (dosya yoksa varsayılanlar)."""
    ayar = dict(VARSAYILAN_AYARLAR)
    try:
        with open(yol, encoding="utf-8") as f:
            ayar.update({k: v for k, v in json.load(f).items() if k in ayar})
    except (OSError, ValueError):
        pass
    if ayar["metrik"] == "jaccard" and veri_boyutu > JACCARD_EN_FAZLA:
        ayar.update(metrik="cosine", agirlik="ikili")
    return ayar


def modeli_getir(veri_yolu: str = VERI_YOLU, model_yolu: str = MODEL_YOLU) -> TarifOnerici:
    """Kayıtlı model güncelse (veriden yeni ve ayarlar aynı) onu yükler, değilse eğitip kaydeder."""
    df = None
    if os.path.exists(model_yolu) and os.path.getmtime(model_yolu) >= os.path.getmtime(veri_yolu):
        try:
            model = TarifOnerici.yukle(model_yolu)
            if model.ayarlar == en_iyi_ayarlar(len(model.tarifler)):
                return model
            print("Model ayarları değişmiş, yeniden eğitiliyor…")
        except Exception as e:                        # bozuk / eski model dosyası
            print(f"Kayıtlı model yüklenemedi ({e}), yeniden eğitiliyor…")
    df = pd.read_csv(veri_yolu)
    model = TarifOnerici(**en_iyi_ayarlar(len(df))).egit(df)
    model.kaydet(model_yolu)
    return model


def sonuclari_yazdir(malzemeler, sonuclar):
    print(f"\nSeçilen malzemeler: {', '.join(malzemeler)}")
    if not sonuclar:
        print("  (uygun tarif bulunamadı)")
    for s in sonuclar:
        eksik = ", ".join(s["missing"]) or "yok"
        print(f"  {s['similarity']:.2f}  {s['name']:<28} eksik: {eksik}")


if __name__ == "__main__":
    df = pd.read_csv(VERI_YOLU)
    model = TarifOnerici(**en_iyi_ayarlar(len(df))).egit(df)
    model.kaydet()

    ornekler = [sys.argv[1:]] if len(sys.argv) > 1 else [
        ["yumurta", "domates", "biber"],
        ["mercimek", "soğan", "havuç"],
        ["kıyma", "patates", "soğan"],
        ["süt", "şeker", "pirinç"],
        ["yufka", "peynir", "maydanoz"],
    ]
    for girdi in ornekler:
        sonuclari_yazdir(girdi, model.oner(girdi, k=3))
        ek = model.bir_malzeme_daha(girdi, k=3)
        for s in ek["suggestions"]:
            print(f"     🛒 {s['ingredient']} alırsan: {s['complete']} tarif eksiksiz, "
                  f"{s['almost']} tarif 1 eksikle")

    ilk = int(df["id"].iloc[0])
    print(f"\n'{df['name'].iloc[0]}' tarifine benzeyenler:")
    for b in model.benzer_tarifler(ilk, k=3):
        print(f"  {b['similarity']:.2f}  {b['name']}")
