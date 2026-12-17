"""
Ne Pişirsem? - Veri Ön İşleme Betiği
Sorumlu: Kasım Can Yıldırım

Turkish Recipe Corpus (Ethosoft/Turkish-Recipe-Corpus, "structured") veri setini
okur; gereksiz sütunları atar, eksik / hatalı / yinelenen kayıtları filtreler,
malzeme adlarını standartlaştırır ve kategorileri düzenler.
Çıktı: data/processed/recipes_clean.csv.gz (sıkıştırılmış CSV)

Kullanım:
    python preprocessing/download_dataset.py        # önce veri setini indir (bir kez)
    python preprocessing/clean_data.py              # indirilen veri varsa onu, yoksa örnek veriyi işler
    python preprocessing/clean_data.py --input data/raw/sample_recipes.csv
    python preprocessing/clean_data.py --limit 20000

Desteklenen formatlar: .parquet, .csv, .json, .jsonl
"""

import argparse
import html
import os
import re
from collections import Counter

import pandas as pd

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GERCEK_VERI = os.path.join(PROJE_KOKU, "data", "raw", "turkish_recipe_corpus.parquet")
ORNEK_VERI = os.path.join(PROJE_KOKU, "data", "raw", "sample_recipes.csv")
# Sıkıştırılmış CSV: 74 bin tarif ~80 MB yerine ~20 MB → GitHub'a yüklenebilir, pandas doğrudan okur
VARSAYILAN_CIKTI = os.path.join(PROJE_KOKU, "data", "processed", "recipes_clean.csv.gz")

# Veri setlerinde sütun adları farklı olabilir; hepsini ortak adlara eşliyoruz.
SUTUN_ESLESTIRME = {
    "recipe_name": "name", "title": "name", "name": "name", "isim": "name", "baslik": "name",
    "ingredients": "ingredients", "malzemeler": "ingredients",
    "steps": "instructions", "instructions": "instructions", "directions": "instructions",
    "tarif": "instructions", "hazirlanis": "instructions", "yapılışı": "instructions",
    "category": "category", "kategori": "category",
}
KULLANILACAK_SUTUNLAR = ["name", "category", "ingredients", "instructions"]

# ---------------------------------------------------------------------------
# Malzeme adı temizleme kuralları
# ---------------------------------------------------------------------------

# Miktar, ölçü ve tarif kelimeleri (malzeme adından silinir). Çok kelimeliler önce gelir.
OLCU_VE_TARIF_KELIMELERI = [
    "su bardağı", "şu bardağı", "çay bardağı", "yemek kaşığı", "tatlı kaşığı", "çay kaşığı", "kahve kaşığı",
    "çorba kaşığı", "bi miktar", "miktar", "alabildiğince", "alabildiğine", "alabildiği", "yaklaşık",
    "kullandım", "fiske", "cimdik", "dolu",
    "kahve fincanı", "avuç içi", "oda sıcaklığında", "isteğe bağlı", "isteğe göre",
    "aldığı kadar", "yeteri kadar", "orta boy", "büyük boy", "küçük boy",
    "bardak", "bardağı", "kaşık", "kaşığı", "fincan", "kase", "kâse", "paket", "kutu", "kavanoz",
    "adet", "tane", "dilim", "diş", "dal", "demet", "tutam", "çimdik", "avuç", "baş", "parça",
    "yaprak", "litre", "lt", "ml", "cl", "kg", "gr", "gram", "g", "kilo",
    "yarım", "çeyrek", "buçuk", "bir", "iki", "üç", "dört", "beş", "altı", "on",
    "büyük", "küçük", "orta", "boy", "boyda", "iri", "ince", "kalın",
    "kıyılmış", "doğranmış", "rendelenmiş", "haşlanmış", "soyulmuş", "dilimlenmiş", "ezilmiş",
    "eritilmiş", "çekilmiş", "kavrulmuş", "süzülmüş", "yıkanmış", "ayıklanmış", "temizlenmiş",
    "ılık", "soğuk", "kaynar", "kaynamış", "sıcak", "kadar", "yeteri", "yeterince", "biraz",
    "bolca", "az", "tepeleme", "silme", "dolusu", "ya", "da", "ile", "için", "bi",
]
OLCU_DESENI = re.compile(
    r"\b(" + "|".join(sorted(map(re.escape, OLCU_VE_TARIF_KELIMELERI), key=len, reverse=True)) + r")\b"
)
AMAC_DESENI = re.compile(r"\b\w+(mak|mek|ması|mesi)\s+için\b|\büzeri\w*\s+için\b|\bservis\w*\s+için\b")
ALTERNATIF_DESENI = re.compile(r"\s+(?:veya|ya da|yada|yahut)\s+|(?<!\d)\s*/\s*(?!\d)")

# Farklı yazımları tek bir standart ada çeviren sözlük
ESANLAMLILAR = {
    "sıvıyağ": "sıvı yağ", "sıvı yağı": "sıvı yağ", "yağ": "sıvı yağ", "ayçiçek yağı": "sıvı yağ",
    "kızartmalık sıvı yağ": "sıvı yağ", "kızartmalık yağ": "sıvı yağ",
    "zeytin yağı": "zeytinyağı", "zeytinyağ": "zeytinyağı", "sızma zeytinyağı": "zeytinyağı",
    "şu": "su", "kuru soğan": "soğan", "soğanı": "soğan", "domatesi": "domates", "domatesler": "domates",
    "kırmızı mercimek": "mercimek", "ince bulgur": "bulgur", "pilavlık bulgur": "bulgur",
    "köftelik bulgur": "bulgur", "tavuk göğsü": "tavuk", "tavuk but": "tavuk",
    "tavuk eti": "tavuk", "kaşar peyniri": "kaşar", "rendelenmiş kaşar": "kaşar",
    "kuru nane": "nane", "kuru maya": "maya", "yaş maya": "maya", "instant maya": "maya",
    "ılık su": "su", "sıcak su": "su", "tavuk suyu": "su", "et suyu": "su",
    "sivri biber": "biber", "yeşil biber": "biber", "çarliston biber": "biber",
    "kırmızı biber": "kırmızı biber", "toz biber": "kırmızı biber",
    "beyaz peynir": "peynir", "pirinç unu": "un", "buğday unu": "un",
    "pudra şekeri": "şeker", "toz şeker": "şeker", "toz şekeri": "şeker", "bayat ekmek": "ekmek",
    "kuşbaşı et": "et", "dana eti": "et", "kuzu eti": "et", "dana kuşbaşı": "et",
    "dana kıyma": "kıyma", "kıyma eti": "kıyma", "bitter çikolata": "çikolata",
    "kuru kekik": "kekik", "yumurtalar": "yumurta", "yumurta sarısı": "yumurta",
    "yumurta akı": "yumurta", "yumurtanın sarısı": "yumurta", "patatesler": "patates",
    "domates salçası": "salça", "biber salçası": "salça", "süzme yoğurt": "yoğurt",
    "kabartma tozu": "kabartma tozu", "kabartma tozu yarım paket": "kabartma tozu",
    "vanilin": "vanilya", "sarımsak dişi": "sarımsak", "limon suyu": "limon",
    "tavuk kuşbaşı": "tavuk", "tavuk baget": "tavuk", "bütün tavuk": "tavuk",
    "limonun suyu": "limon", "limon kabuğu": "limon kabuğu rendesi",
    "toz kırmızı biber": "kırmızı biber", "pul kırmızı biber": "pul biber",
    "kırmızı pul biber": "pul biber", "çiğ köftelik bulgur": "bulgur",
    "margarin": "tereyağı", "kaymak": "kaymak", "galeta unu": "galeta unu",
}
# Tekil hale getirmek için denenecek Türkçe ekler (sık geçen bir köke ulaşırsa kullanılır)
EKLER = ["leri", "ları", "ler", "lar", "sı", "si", "su", "sü", "nı", "ni", "yı", "yi", "ı", "i", "u", "ü"]

# Bir "malzeme" bu kadar kelimeden uzunsa malzeme değil açıklama/nottur
EN_FAZLA_KELIME = 3

# Nadir bir ad ("doğal kesme makarna") silinmeden önce sondaki kelimelere geri çekilir
# ("kesme makarna" → "makarna"); hedef en az bu kadar tarifte geçmelidir.
GERI_CEKILME_MIN_FREKANS = 30
# Geri çekilmede hedef olamayacak sık ama malzeme olmayan adlar (ek, sıfat, not, mutfak gereci)
GERI_CEKILME_YASAK = {
    "suyu", "sosu", "içi", "hamuru", "üzerine", "sarısı üzerine", "ölçüsü", "kırmızı", "yeşil", "sarı",
    "taze", "kuru", "sütlü", "sıvı", "göbek", "but", "cam", "kürdan", "salamura", "kabartma", "bitter",
    "yağlı kağıt", "buzdolabı poşeti", "fırın poşeti", "istediğiniz baharatlar", "sapı", "kabuğu",
    "rendesi", "yaprağı", "tozu", "unu", "yağı",
    # Bozuk yazımlar: yasaklanınca bir sonraki kelimeye ("su", "karabiber") geri çekilir
    "su su", "un un", "er karabiber", "dış sarımsak", "bağ maydanoz", "bağ roka", "kıyım maydanoz",
}

# ---------------------------------------------------------------------------
# Kategori kuralları
# ---------------------------------------------------------------------------

# Veri setindeki kategori adlarını arayüzde gösterilecek adlara çevirir
KATEGORI_ESLESTIRME = {
    "tatlı & pasta": "Tatlı", "tatlı": "Tatlı",
    "börek & hamur": "Hamur İşi", "hamur işi": "Hamur İşi",
    "et yemekleri": "Et Yemekleri", "tavuk & kümes": "Tavuk Yemekleri",
    "balık & deniz": "Balık & Deniz Ürünleri",
    "salata & meze": "Salata & Meze", "salata": "Salata & Meze",
    "sebze & zeytinyağlı": "Sebze & Zeytinyağlı",
    "pilav & tahıl": "Pilav & Makarna", "çorba": "Çorba", "kahvaltılık": "Kahvaltılık",
    "içecek & şurup": "İçecek", "ana yemek": "Ana Yemek", "ara sıcak": "Ara Sıcak",
}
# Kategorisi "diğer" veya boş olan tarifler için yemek adından kategori tahmini (sıra önemli)
KATEGORI_ANAHTARLARI = [
    ("Çorba", [r"çorba"]),
    ("İçecek", [r"limonata", r"şerbet", r"ayran", r"smoothie", r"kokteyl", r"milkshake", r"\bçayı?\b",
                r"kahve(?!lik)", r"\bsalep"]),
    ("Tatlı", [r"tatlı", r"\bkek(\b|i\b|ler)", r"pasta", r"helva", r"sütlaç", r"muhallebi", r"puding",
               r"revani", r"baklava", r"kurabiye", r"şekerpare", r"kazandibi", r"supangle", r"lokma",
               r"tulumba", r"browni", r"cheesecake", r"tiramisu", r"profiterol", r"dondurma",
               r"reçel", r"marmelat", r"komposto", r"\bkrem\b", r"\bturta", r"cupcake", r"muffin",
               r"aşure", r"tavukgöğsü", r"künefe", r"\bmuzlu", r"çikolatalı"]),
    ("Salata & Meze", [r"salata", r"cacık", r"kısır", r"piyaz", r"\bezme", r"meze", r"humus",
                       r"haydari", r"turşu", r"\bsos\b"]),
    ("Hamur İşi", [r"börek", r"poğaça", r"\bpide", r"lahmacun", r"gözleme", r"açma\b", r"simit",
                   r"çörek", r"ekmeğ?i?\b", r"pizza", r"mantı", r"bazlama", r"katmer", r"\bhamur"]),
    ("Kahvaltılık", [r"menemen", r"omlet", r"yumurta", r"\btost", r"krep", r"pişi", r"çılbır",
                     r"kahvaltı", r"pankek", r"\bpancake"]),
    ("Pilav & Makarna", [r"pilav", r"makarna", r"erişte", r"spagetti", r"noodle", r"risotto", r"lazanya"]),
    ("Balık & Deniz Ürünleri", [r"balık", r"levrek", r"hamsi", r"somon", r"karides", r"midye",
                                r"\bton\b", r"palamut", r"çipura", r"kalamar"]),
    ("Tavuk Yemekleri", [r"tavuk", r"piliç", r"hindi", r"kanat", r"baget"]),
    ("Et Yemekleri", [r"köfte", r"kebap", r"kebab", r"kıyma", r"\bet\b", r"\betli\b", r"kavurma",
                      r"kuzu", r"dana", r"biftek", r"ciğer", r"sucuk", r"pirzola", r"rosto", r"\bkuşbaşı"]),
    ("Sebze & Zeytinyağlı", [r"zeytinyağlı", r"dolma", r"sarma", r"türlü", r"patlıcan", r"kabak",
                             r"fasulye", r"enginar", r"ıspanak", r"pırasa", r"bezelye", r"bamya",
                             r"karnabahar", r"brokoli", r"musakka", r"nohut", r"mercimek"]),
]
KATEGORI_DESENLERI = [(k, re.compile("|".join(d))) for k, d in KATEGORI_ANAHTARLARI]

# Hazırlanış adımlarında atılacak satırlar (veri setindeki "... tarihinde güncellendi" altbilgisi)
ADIM_ALTBILGI = re.compile(r"\d{1,2}\.\d{1,2}\.\d{4}.*tarihinde güncellendi", re.IGNORECASE)
ADIM_NUMARASI = re.compile(r"^\s*\d+\s*[.)\-:]\s*")


# ---------------------------------------------------------------------------
# Yardımcı fonksiyonlar
# ---------------------------------------------------------------------------

def turkce_kucuk_harf(metin: str) -> str:
    """Python'un lower() fonksiyonu 'I' ve 'İ' harflerini yanlış çevirir."""
    return str(metin).replace("I", "ı").replace("İ", "i").lower()


BOZUK_HTML_VARLIGI = re.compile(r"&\s*(amp|quot|apos|lt|gt|nbsp|#\d+|#x[0-9a-f]+)\s*;", re.IGNORECASE)


def html_duzelt(metin):
    """'P & amp ; amp ;Back' → 'P &Back': boşluklu / iç içe HTML varlık kalıntılarını çözer."""
    if not isinstance(metin, str) or "&" not in metin:
        return metin
    for _ in range(5):                                 # "&amp;amp;" gibi iç içe kaçışlar
        yeni = html.unescape(BOZUK_HTML_VARLIGI.sub(lambda m: f"&{m.group(1).lower()};", metin))
        if yeni == metin:
            break
        metin = yeni
    return metin


def liste_mi(deger) -> bool:
    return isinstance(deger, (list, tuple)) or type(deger).__name__ == "ndarray"


def ogelere_ayir(deger) -> list:
    """Malzeme alanını madde listesine çevirir.
    Liste ise maddeler korunur; metin ise satır / noktalı virgül / virgülden bölünür."""
    if liste_mi(deger):
        return [str(x).strip() for x in deger if str(x).strip()]
    if not isinstance(deger, str) or not deger.strip():
        return []
    d = deger.strip()
    if d.startswith("[") and d.endswith("]"):                 # "['2 domates', '1 soğan']"
        icerik = re.findall(r"['\"](.*?)['\"]", d)
        if icerik:
            return [x.strip() for x in icerik if x.strip()]
    return [x.strip() for x in re.split(r"[\n;,]", d) if x.strip()]


def malzeme_metnine_cevir(deger) -> str:
    """['2 domates', '1 soğan'] → '2 domates, 1 soğan' (geriye dönük uyumluluk için)"""
    ogeler = ogelere_ayir(deger)
    return ", ".join(ogeler) if ogeler else deger


def adimlari_duzenle(deger) -> str:
    """Hazırlanış adımlarını numarasız, altbilgisiz, satır satır metne çevirir."""
    if liste_mi(deger):
        adimlar = [str(x) for x in deger]
    elif isinstance(deger, str):
        adimlar = deger.split("\n") if "\n" in deger else [deger]
    else:
        return ""
    temiz = []
    for a in adimlar:
        a = re.sub(r"\s+", " ", ADIM_NUMARASI.sub("", a)).strip()
        if a and not ADIM_ALTBILGI.search(a):
            temiz.append(a)
    return "\n".join(temiz)


def kategori_tahmin_et(yemek_adi: str) -> str:
    ad = turkce_kucuk_harf(yemek_adi or "")
    for kategori, desen in KATEGORI_DESENLERI:
        if desen.search(ad):
            return kategori
    return "Diğer"


def kategori_ve_kaynak(kategori, yemek_adi: str):
    """(kategori, kaynak) döndürür. kaynak: 'veri' = veri setindeki etiket,
    'kural' = kategori yoktu / 'diğer' idi, yemek adından kelime kurallarıyla tahmin edildi.
    'kural' olanlar daha sonra ml/category_model.py ile makine öğrenmesiyle yeniden sınıflandırılır."""
    k = turkce_kucuk_harf(kategori).strip() if isinstance(kategori, str) else ""
    if k in KATEGORI_ESLESTIRME:
        return KATEGORI_ESLESTIRME[k], "veri"
    if k in ("", "nan", "none", "<na>", "diğer", "diger", "other"):
        return kategori_tahmin_et(yemek_adi), "kural"
    return kategori.strip()[:1].upper() + kategori.strip()[1:], "veri"


def kategori_duzenle(kategori, yemek_adi: str) -> str:
    return kategori_ve_kaynak(kategori, yemek_adi)[0]


def malzeme_adini_temizle(ham: str) -> str:
    """'2 adet Kuru Soğan' → 'soğan', 'İnce kıyılmış maydanoz avuç içi kadar' → 'maydanoz'.
    Malzeme olmayan uzun açıklamalar için boş metin döndürür."""
    m = turkce_kucuk_harf(ham)
    m = re.sub(r"\(.*?\)|\[.*?\]", " ", m)           # parantez içleri
    m = m.split(":")[-1]                             # "hamuru için: un" → "un"
    m = ALTERNATIF_DESENI.split(m)[0]                # "tereyağı veya margarin" → "tereyağı"
    m = AMAC_DESENI.sub(" ", m)                      # "kızartmak için sıvı yağ" → "sıvı yağ"
    m = re.sub(r"[\d.,/½¼¾⅓–\-%]+", " ", m)          # sayılar, kesirler, aralıklar
    m = re.sub(r"[^a-zçğıöşüâîû\s]", " ", m)         # noktalama
    m = OLCU_DESENI.sub(" ", m)                      # ölçü ve tarif kelimeleri
    m = re.sub(r"\s+", " ", m).strip()
    m = ESANLAMLILAR.get(m, m)
    if not m or len(m) < 2 or len(m.split()) > EN_FAZLA_KELIME:
        return ""
    return m


def malzeme_listesi_cikar(malzeme_alani) -> list:
    """Malzeme alanından (liste veya metin) benzersiz, standart malzeme adları listesi üretir."""
    sonuc = []
    for oge in ogelere_ayir(malzeme_alani):
        # "Tuz, karabiber, pul biber" gibi tek maddede birden fazla malzeme olabilir
        for parca in re.split(r"[,;]|\s+ve\s+", turkce_kucuk_harf(oge)):
            ad = malzeme_adini_temizle(parca)
            if ad and ad not in sonuc:
                sonuc.append(ad)
    return sonuc


def ekleri_birlestir(listeler: pd.Series) -> pd.Series:
    """'domatesleri', 'soğanı' gibi ekli yazımları, veri setinde daha sık geçen köke çevirir."""
    sayac = Counter(m for l in listeler for m in l)
    harita = {}
    for ad, adet in sayac.items():
        for ek in EKLER:
            kok = ad[: -len(ek)]
            if ad.endswith(ek) and len(kok) >= 3 and sayac.get(kok, 0) > adet:
                harita[ad] = kok
                break
    if not harita:
        return listeler
    return listeler.map(lambda l: list(dict.fromkeys(harita.get(m, m) for m in l)))


# ---------------------------------------------------------------------------
# Boru hattı adımları
# ---------------------------------------------------------------------------

def varsayilan_girdi() -> str:
    return GERCEK_VERI if os.path.exists(GERCEK_VERI) else ORNEK_VERI


def veriyi_oku(yol: str, limit: int = 0) -> pd.DataFrame:
    if yol.endswith(".parquet"):
        df = pd.read_parquet(yol)
    elif yol.endswith(".json"):
        df = pd.read_json(yol)
    elif yol.endswith(".jsonl"):
        df = pd.read_json(yol, lines=True)
    else:
        df = pd.read_csv(yol)
    if limit:
        df = df.head(limit)
    print(f"[1] Veri okundu: {len(df)} kayıt ({os.path.basename(yol)}), sütunlar: {list(df.columns)}")
    return df


def sutunlari_duzenle(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={c: SUTUN_ESLESTIRME.get(turkce_kucuk_harf(c), c) for c in df.columns})
    df = df.loc[:, ~df.columns.duplicated()]
    if "category" not in df.columns:
        df["category"] = ""
    eksik = [s for s in KULLANILACAK_SUTUNLAR if s not in df.columns]
    if eksik:
        raise ValueError(
            f"Gerekli sütunlar bulunamadı: {eksik}. Veri setindeki sütunlar: {list(df.columns)}. "
            "SUTUN_ESLESTIRME sözlüğüne bu sütun adlarını ekleyin."
        )
    atilan = [c for c in df.columns if c not in KULLANILACAK_SUTUNLAR]
    print(f"[2] Gereksiz sütunlar atıldı: {atilan}")
    df = df[KULLANILACAK_SUTUNLAR].copy()
    # Malzemeler: her madde ayrı satırda (görüntüleme için); adımlar: numarasız, satır satır
    df["ingredients"] = df["ingredients"].map(lambda d: "\n".join(ogelere_ayir(d)))
    df["instructions"] = df["instructions"].map(adimlari_duzenle)
    return df


def eksikleri_temizle(df: pd.DataFrame) -> pd.DataFrame:
    once = len(df)
    df["name"] = df["name"].astype("string").map(html_duzelt).astype("string").str.replace(r"\s+", " ", regex=True).str.strip()
    for s in ["ingredients", "instructions"]:
        df[s] = df[s].astype("string").map(html_duzelt).astype("string").str.strip()
    df = df.dropna(subset=["name", "ingredients", "instructions"])
    df = df[(df["name"] != "") & (df["ingredients"] != "") & (df["instructions"] != "")].copy()
    sonuc = [kategori_ve_kaynak(k, n) for k, n in zip(df["category"], df["name"])]
    df["category"] = [k for k, _ in sonuc]
    df["category_source"] = [s for _, s in sonuc]
    print(f"[3] Eksik kayıtlar silindi: {once - len(df)} kayıt")
    return df


def yinelenenleri_temizle(df: pd.DataFrame) -> pd.DataFrame:
    once = len(df)
    anahtar = df["name"].map(turkce_kucuk_harf) + "|" + df["ingredients"].map(turkce_kucuk_harf)
    df = df[~anahtar.duplicated()]
    print(f"[4] Yinelenen kayıtlar silindi: {once - len(df)} kayıt")
    return df


def geri_cekilme_haritasi(sayac: Counter, min_frekans: int, hedef_esik: int) -> dict:
    """Nadir adları (< min_frekans) sondaki kelimelerinden ilk sık (>= hedef_esik) ve
    yasak olmayan ada eşler: 'doğal kesme makarna' → 'kesme makarna' ya da 'makarna'."""
    harita = {}
    for ad, adet in sayac.items():
        if adet >= min_frekans:
            continue
        kelimeler = ad.split()
        for i in range(1, len(kelimeler)):
            hedef = " ".join(kelimeler[i:])
            hedef = ESANLAMLILAR.get(hedef, hedef)      # "yemek limon suyu" → "limon suyu" → "limon"
            if hedef not in GERI_CEKILME_YASAK and sayac.get(hedef, 0) >= hedef_esik:
                harita[ad] = hedef
                break
    return harita


def malzemeleri_standartlastir(df: pd.DataFrame, min_frekans: int = 0, hedef_esik: int = 0) -> pd.DataFrame:
    """Malzeme adlarını standartlaştırır. min_frekans: bir malzeme en az bu kadar tarifte
    geçmiyorsa (yazım hatası, nadir ürün) önce sondaki kelimelerine geri çekilir, sık bir ada
    ulaşamazsa model özelliklerinden çıkarılır. hedef_esik: geri çekilme hedefinin en az
    frekansı. 0 = otomatik."""
    listeler = df["ingredients"].map(malzeme_listesi_cikar)
    listeler = ekleri_birlestir(listeler)

    if min_frekans == 0:
        min_frekans = 1 if len(df) < 1000 else 3
    if hedef_esik == 0:
        hedef_esik = max(min_frekans, GERI_CEKILME_MIN_FREKANS if len(df) >= 1000 else 0)
    sayac = Counter(m for l in listeler for m in l)
    harita = geri_cekilme_haritasi(sayac, min_frekans, hedef_esik)
    if harita:
        listeler = listeler.map(lambda l: list(dict.fromkeys(harita.get(m, m) for m in l)))
    gecerli = {m for m, n in sayac.items() if n >= min_frekans}
    df = df.copy()
    df["ingredient_list"] = listeler.map(lambda l: [m for m in l if m in gecerli])

    once = len(df)
    df = df[df["ingredient_list"].map(len) >= 2]   # 2'den az malzemeli tarifler hatalı sayılır
    print(f"[5] Malzemeler standartlaştırıldı: {len(sayac)} farklı ad → {len(gecerli)} malzeme "
          f"(en az {min_frekans} tarifte geçenler; {len(harita)} nadir ad sondaki kelimelerine "
          f"geri çekildi). Hatalı tarif silindi: {once - len(df)}")
    df["ingredients_clean"] = df["ingredient_list"].map(lambda l: "|".join(l))
    return df


def kaydet(df: pd.DataFrame, yol: str) -> pd.DataFrame:
    df = df.reset_index(drop=True)
    df.insert(0, "id", range(1, len(df) + 1))
    cikti = df[["id", "name", "category", "ingredients", "ingredients_clean", "instructions", "category_source"]]
    os.makedirs(os.path.dirname(os.path.abspath(yol)), exist_ok=True)
    # mtime=0: aynı veri her seferinde birebir aynı .gz dosyasını üretir (Git boşuna değişiklik görmez)
    sikistirma = {"method": "gzip", "mtime": 0} if yol.endswith(".gz") else None
    cikti.to_csv(yol, index=False, encoding="utf-8", compression=sikistirma)
    boyut = os.path.getsize(yol) / 1024 / 1024
    print(f"[6] Temiz veri kaydedildi: {yol} ({len(cikti)} tarif, {boyut:.1f} MB)")
    return cikti


def ozet_yazdir(df: pd.DataFrame) -> None:
    tum = df["ingredients_clean"].str.split("|").explode()
    print("\n--- ÖZET ---")
    print("Kategori dağılımı:\n", df["category"].value_counts().to_string())
    kural = int((df["category_source"] == "kural").sum())
    print(f"Kategorisi veri setinde olmayan ('diğer') ve kurallarla tahmin edilen: {kural} tarif "
          "→ daha iyi sınıflandırma için: python ml/category_model.py")
    print(f"Farklı malzeme sayısı: {tum.nunique()}")
    print(f"Tarif başına ortalama malzeme: {df['ingredients_clean'].str.count('[|]').add(1).mean():.2f}")
    print("En sık 15 malzeme:\n", tum.value_counts().head(15).to_string())


def temizle(girdi: str, cikti: str = VARSAYILAN_CIKTI, limit: int = 0, min_frekans: int = 0) -> pd.DataFrame:
    df = veriyi_oku(girdi, limit)
    df = sutunlari_duzenle(df)
    df = eksikleri_temizle(df)
    df = yinelenenleri_temizle(df)
    df = malzemeleri_standartlastir(df, min_frekans)
    return kaydet(df, cikti)


def main():
    ap = argparse.ArgumentParser(description="Turkish Recipe Corpus ön işleme")
    ap.add_argument("--input", default=None,
                    help="Girdi dosyası (varsayılan: indirilen veri seti, yoksa örnek veri)")
    ap.add_argument("--output", default=VARSAYILAN_CIKTI)
    ap.add_argument("--limit", type=int, default=0, help="Sadece ilk N kaydı işle (0 = hepsi)")
    ap.add_argument("--min-frekans", type=int, default=0,
                    help="Bir malzemenin modelde kullanılması için geçmesi gereken en az tarif sayısı (0 = otomatik)")
    args = ap.parse_args()

    girdi = args.input or varsayilan_girdi()
    if girdi == ORNEK_VERI and not args.input:
        print("NOT: data/raw/turkish_recipe_corpus.parquet bulunamadı, örnek veri kullanılıyor.\n"
              "     Gerçek veri için önce: python preprocessing/download_dataset.py\n")
    ozet_yazdir(temizle(girdi, args.output, args.limit, args.min_frekans))


if __name__ == "__main__":
    main()
