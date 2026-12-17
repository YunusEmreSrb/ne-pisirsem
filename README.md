# 🍲 Ne Pişirsem? – Makine Öğrenmesi Destekli Yemek Tarifi Öneri Sistemi

**BM201 İleri Programlama – Grup 3**

Kullanıcının evinde bulunan malzemelere göre yapabileceği yemekleri **makine öğrenmesi** ile öneren web uygulaması. İki model kullanılır: tarif önerisi için **K-Nearest Neighbors (KNN)**, tarif kategorisi tahmini için **sınıflandırma modelleri** (Naive Bayes, Logistic Regression, Random Forest). Veri seti: **Turkish Recipe Corpus** (Ethosoft, ~74.768 Türkçe tarif).

## Özellikler

- **Tarifleri görüntüleme:** Yemek adı, malzeme listesi ve adım adım hazırlanışı
- **Arama ve kategoriler:** Yemek adına göre arama (Türkçe harf duyarlı), çorba / ana yemek / tatlı / kahvaltılık vb. kategorilere göre filtreleme, sayfa sayfa yükleme
- **Malzemeye göre öneri:** Seçilen malzemelere en yakın tarifler KNN modeliyle bulunur ve uygunluğa göre sıralanır; istenirse kategoriyle sınırlandırılır
- **Eksik malzemeler:** Önerilen her tarifte elde olan ve eksik olan malzemeler ayrı gösterilir
- **Favoriler:** Tarifler favorilere eklenip “Favorilerim” sayfasından tekrar görüntülenebilir
- **🛒 Bir malzeme daha alsan…:** Seçilen malzemelere hangi tek malzeme eklenirse kaç tarifin eksiksiz yapılabileceğini gösterir (tıklayınca malzeme eklenir). Elindekilerle şu an yapılabilecek tüm tarifler de sayfa sayfa listelenebilir.
- **Daha fazla öneri:** İlk 8 önerinin ardından 8'er öneri daha yüklenebilir
- **Benzer tarifler:** Her tarif sayfasında malzeme olarak en çok benzeyen tarifler (KNN)
- **🗓️ Haftalık menü planlayıcı:** Evdeki malzemelere göre 7 günlük menü hazırlar. Malzemeleri günler arasında ortak kullanan tarifleri seçerek markete gidip alınacak malzeme sayısını en aza indirir; birleşik alışveriş listesi üretir
- **Kategori tahmini:** Veri setinde kategorisi olmayan ("diğer") ~20 bin tarifin kategorisi sınıflandırma modeliyle tahmin edilir; bu tariflerde 🤖 rozeti görünür

## Ekip ve Modüller

| Üye | Modül | Dosyalar |
|---|---|---|
| Kasım Can Yıldırım | Veri setini indirme, ön işleme, SQLite'a aktarım, **kategori tahmin modeli** | `preprocessing/`, `ml/category_model.py`, `data/` |
| Yunus Emre Sarıbacak | KNN öneri modeli, TF-IDF karşılaştırması, benzer tarifler, "bir malzeme daha", tarif listeleme JS | `ml/recommender.py`, `ml/evaluate.py`, notebook, `frontend/static/js/recipes.js`, `ml_ekstra.js` |
| Mustafa Mert Doğan | Flask backend, SQLite tabloları, API uç noktaları | `backend/` |
| Tarık Okur | Web arayüzü, Fetch API entegrasyonu, **haftalık menü planlama algoritması** | `frontend/`, `ml/menu_planlayici.py`, `backend/menu.py` |
| Ortak | Uçtan uca test, dokümantasyon | `tests/`, `run_tests.py`, `README.md`, `requirements.txt`, `.gitignore` |

## Teknolojiler

Python · Pandas · NumPy · Scikit-learn · SciPy (seyrek matris) · Hugging Face `datasets` · Google Colab · Flask · SQLite · HTML · CSS · JavaScript (Fetch API) · Git/GitHub

## Veri Seti

[Ethosoft/Turkish-Recipe-Corpus](https://huggingface.co/datasets/Ethosoft/Turkish-Recipe-Corpus), `structured` yapılandırması: yemek adı, malzeme listesi, hazırlanış adımları ve kategori bilgisi içeren yaklaşık 74.768 Türkçe tarif. Temizleme sonrası (eksik/yinelenen kayıtlar elenince) veri setinde 71.755 tarif kalır. Lisans: CC BY 4.0 (kaynak gösterilerek kullanılabilir).

```python
from datasets import load_dataset
ds = load_dataset("Ethosoft/Turkish-Recipe-Corpus", "structured")
```

Ham veri seti büyük olduğu için GitHub'a yüklenmez; `preprocessing/download_dataset.py` ile indirilir. **Temizlenmiş veri** ise sıkıştırılmış olarak repoda bulunur (`data/processed/recipes_clean.csv.gz`), yani depoyu klonlayan herkes indirme yapmadan uygulamayı çalıştırabilir. Testler her zaman `data/raw/sample_recipes.csv` içindeki küçük örnek veriyi kullanır.

## Kurulum ve Çalıştırma

```bash
git clone https://github.com/YunusEmreSrb/ne-pisirsem.git
cd ne-pisirsem
python -m venv venv
source venv/Scripts/activate        # Git Bash (Windows)  |  Mac/Linux: source venv/bin/activate
pip install -r requirements.txt

python backend/app.py      # → http://127.0.0.1:5000
```

Hata ayıklama modu varsayılan olarak kapalıdır; geliştirirken açmak için: `FLASK_DEBUG=1 python backend/app.py`.

Temizlenmiş veri repoda hazır olduğu için bu kadarı yeterlidir. Veriyi baştan üretmek (ör. temizleme kodu değiştiğinde) için önce veri hazırlama / değerlendirme paketlerini (`datasets`, `pyarrow`, `matplotlib`, `tabulate`) kurun:

```bash
pip install -r requirements-dev.txt        # requirements.txt + veri hazırlama ve rapor paketleri
python preprocessing/download_dataset.py   # veri setini Hugging Face'ten indir (bir kez, birkaç dakika)
python preprocessing/clean_data.py         # temizle → data/processed/recipes_clean.csv.gz (~10 sn)
python ml/category_model.py                # kategori modelini eğit, "diğer" tarifleri sınıflandır (~1 dk)
python preprocessing/import_to_sqlite.py --reset
python ml/evaluate.py                      # öneri modelini değerlendir, en iyi ayarı seç (~1 dk)
```

> ⚠️ `import_to_sqlite.py --reset` tarifleri yeniden aktarırken **favorileri de siler**.

İlk açılışta veritabanı (`backend/ne_pisirsem.db`) ve model dosyası (`ml/model/knn_model.joblib`) otomatik oluşturulur.

Daha önce örnek veriyle çalıştırdıysanız ve veritabanı zaten varsa, gerçek veriye geçerken veritabanını yeniden doldurun:

```bash
python preprocessing/import_to_sqlite.py --reset
```

## Testler

```bash
python run_tests.py
```

Testler yalnızca `requirements.txt` paketleriyle çalışır (küçük örnek veriyi kullanır); `requirements-dev.txt` gerekmez. `matplotlib` / `tabulate` kuruluysa rapor testleri grafik ve Markdown tablo da üretir, değilse bu adımlar atlanır.

| Test | Kapsam |
|---|---|
| `preprocessing/test_clean_data.py` | Veri setinin şeması ve zor yazımları (ondalık virgül, "veya", notlar, adım altbilgisi), kategori eşleştirme, eksik/yinelenen kayıt, SQLite aktarımı |
| `ml/test_category_model.py` | Etiketli veri seçimi, modellerin temel çizgiyi geçmesi, "diğer"lerin sınıflandırılması, rapor/model üretimi |
| `ml/test_recommender.py` | Öneri sıralaması, eksik malzemeler, TF-IDF, benzer tarifler, "bir malzeme daha" (kaba kuvvetle karşılaştırma), kaydet/yükle |
| `backend/test_api.py` | Tüm API uç noktaları, sayfalama, Türkçe arama, hata durumları (ondalık/true/sonsuz sayılar, SQLite sınırını aşan id, 50 malzeme ve gövde boyutu sınırı), favoriler, benzer tarifler, eski veritabanı göçü (71 kontrol) |
| `ml/test_menu_planlayici.py` | Menü algoritması: her malzemenin doğru gruba düşmesi, alışveriş listesi tutarlılığı, taban çizgisinden kötü olmama, çeşitlilik, maliyet fonksiyonu, Türkçe büyük harfli aynı adlı tariflerin elenmesi (12 test) |
| `backend/test_menu.py` | Menü sayfası ve API'si, hatalı istekler (19 kontrol) |
| `tests/test_uctan_uca.py` | Ham veri → temizleme → SQLite → model → API → favoriler akışının tamamı |

## Makine Öğrenmesi

### Model 1 – KNN tarif öneri modeli (`ml/recommender.py`)

1. **Özellik çıkarımı:** Her tarifin standartlaştırılmış malzeme listesi `MultiLabelBinarizer` ile 0/1 vektörüne çevrilir (multi-hot). Tuz, su ve karabiber puanlamaya katılmaz (kartlarda "Temel malzemeler (evde var sayıldı)" satırında gösterilir). Nadir malzemeler (3'ten az tarifte geçen) önce sondaki kelimelerine geri çekilir ("doğal kesme makarna" → "makarna"); sık bir ada ulaşamayanlar elenir. 74 bin tarif × binlerce malzeme için **seyrek (sparse) matris** kullanılır.
2. **Ağırlıklandırma:** İkili (0/1) ya da **TF-IDF**. TF-IDF'te "un, şeker" gibi her yerde geçen malzemeler az, "safran" gibi ayırt edici malzemeler çok ağırlık alır.
3. **Model:** Scikit-learn `NearestNeighbors` (KNN). Kategoriye göre öneri için her kategoriye ayrı bir KNN kurulur.
4. **Öneri:** Kullanıcının seçtiği malzemeler aynı vektör uzayına taşınır, en yakın *k* tarif bulunur, benzerliğe ve eksik malzeme sayısına göre sıralanır.
5. **Benzer tarifler:** Aynı model bir tarifin kendi vektörüyle sorgulanır (tarif-tarif KNN).
6. **Bir malzeme daha:** Her tarif için eksik malzeme sayısı seyrek matris çarpımıyla hesaplanır (`eksik = malzeme sayısı − X · kullanıcı vektörü`); sadece 1 eksiği kalan tariflerdeki eksik malzemeler sayılır.
7. **Değerlendirme (Hit@k):** Her test tarifinden malzemelerin bir kısmı rastgele çıkarılır, kalanlarla öneri istenir; orijinal tarifin ilk *k* öneride çıkma oranı ölçülür. **Kosinüs + ikili**, **kosinüs + TF-IDF** ve **Jaccard** karşılaştırılır; en iyisi `ml/en_iyi_ayarlar.json` dosyasına yazılır ve uygulama onu kullanır.
   *Sınırlılık:* Hit@k ayrı bir test kümesiyle ölçülmez; test edilen tarif modelde dururken malzemelerinin bir kısmı çıkarılarak aranır. Bu yüzden ölçüm, görülmemiş tarifler için öneri başarısını değil eksik malzemeyle bilinen tarifi geri bulmayı gösterir. Neredeyse aynı ad ve malzemeli tarifler orijinal tarifin önüne geçebildiğinden skorlar gerçek öneri kalitesinden düşük görünebilir.

```bash
python ml/evaluate.py          # → ml/degerlendirme_sonuclari.md, ml/grafikler/oneri_*.png, ml/en_iyi_ayarlar.json
```

### Haftalık menü optimizasyonu (`ml/menu_planlayici.py`)

Amaç: N günlük menü için markete gidip alınacak **farklı malzeme sayısını en aza indirmek**.

1. **Aday tarifler:** KNN modeliyle kullanıcının malzemelerine en benzer 200 tarif + çeşitlilik için her kategorinin kendi KNN'inden en benzer 30 tarif.
2. **Açgözlü seçim:** Her gün en düşük maliyetli tarif seçilir:
   `maliyet = yeni alınacak − 0,5 × evden kullanılan − 0,25 × önceki günlerden tekrar kullanılan + 1,5 × aynı kategorinin önceki seçim sayısı`.
   Seçilen tarifin eksikleri "alınanlar" kümesine eklenir; sonraki günlerde bunlar bedava sayılır.
3. **Karşılaştırma:** Aynı sayıda tarif sadece benzerlik sırasına göre seçilseydi kaç malzeme gerekeceği hesaplanır; fark, algoritmanın sağladığı tasarruftur.

### Model 2 – Kategori tahmin modeli (`ml/category_model.py`)

Denetimli sınıflandırma: bir tarifin kategorisini malzemelerinden ve adından tahmin eder.

1. **Özellikler:** Malzemeler (TF-IDF, her malzeme bir özellik) + yemek adı (karakter 3–5 gram TF-IDF).
2. **Veri:** Kategorisi veri setinde bulunan tarifler, %80 eğitim / %20 test (kategorilere göre katmanlı).
3. **Modeller:** Naive Bayes, Logistic Regression, Random Forest. Temel çizgi olarak yemek adındaki anahtar kelimelere bakan kurallar kullanılır. Ayrıca en iyi modelin "sadece malzeme" ile başarısı ölçülür (ablasyon).
4. **Ölçütler:** Doğruluk, makro F1, ağırlıklı F1, kategori bazında rapor, karışıklık matrisi.
5. **Uygulama:** En iyi model (makro F1'e göre), kategorisi "diğer" olan tarifleri sınıflandırır. Model yeterince emin değilse (olasılık < 0.5) kelime kuralının tahmini korunur.

```bash
python ml/category_model.py    # → ml/kategori_sonuclari.md, ml/grafikler/kategori_*.png
```

Veri inceleme, model eğitimi ve değerlendirme adımları grafiklerle birlikte Google Colab notebook'unda da bulunur: [`ml/knn_prototype.ipynb`](ml/knn_prototype.ipynb). Notebook veri setini doğrudan Hugging Face'ten indirir.

## API Uç Noktaları

| Metot | Yol | Açıklama |
|---|---|---|
| GET | `/api/recipes?q=&category=&limit=&offset=` | Tarif listeleme, arama, kategori filtresi, sayfalama |
| GET | `/api/recipes/<id>` | Tarif detayı (`is_favorite` dahil) |
| GET | `/api/categories` | Kategori listesi |
| GET | `/api/ingredients` | Tüm malzemeler |
| GET | `/api/stats` | Tarif, kategori ve favori sayıları |
| POST | `/api/recommend` | `{"ingredients": [...], "k": 5, "category": ""}` → KNN önerileri + eksik malzemeler |
| POST | `/api/next-ingredient` | `{"ingredients": [...], "k": 5}` → "bir malzeme daha alsan" önerileri |
| POST | `/api/menu-plan` | `{"ingredients": [...], "days": 7, "diverse": true}` → haftalık menü, alışveriş listesi, tasarruf özeti |
| POST | `/api/makeable` | `{"ingredients": [...], "limit": 20, "offset": 0}` → eksiksiz yapılabilecek tarifler (sayfa sayfa) |
| GET | `/api/recipes/<id>/similar?k=6` | Benzer tarifler |
| GET | `/api/favorites` | Favori tarifler |
| POST | `/api/favorites` | `{"recipe_id": 1}` favoriye ekle |
| DELETE | `/api/favorites/<id>` | Favoriden çıkar |

## Sayfalar

| Yol | Sayfa |
|---|---|
| `/` | Ana sayfa: tarif listesi, arama, kategori filtresi |
| `/malzemeler` | Malzeme seçme ve öneri sonuçları |
| `/tarif/<id>` | Tarif detayı (seçili malzemelere göre eksikler) |
| `/menu` | Haftalık menü planlayıcı |
| `/favoriler` | Favori tarifler |

## Klasör Yapısı

```
ne-pisirsem/
├── data/raw/sample_recipes.csv          # küçük örnek veri (testler için)
├── data/raw/turkish_recipe_corpus.parquet   # indirilen ham veri seti (GitHub'a yüklenmez)
├── data/processed/recipes_clean.csv.gz  # temizlenmiş veri (sıkıştırılmış, repoda)
├── preprocessing/                       # download_dataset.py, clean_data.py, import_to_sqlite.py, testler
├── ml/                                  # recommender.py, evaluate.py, category_model.py, menu_planlayici.py, knn_prototype.ipynb,
│                                        #   test_recommender.py, test_category_model.py, test_menu_planlayici.py
├── ml/grafikler/                        # model sonuç grafikleri (raporda kullanılır)
├── backend/                             # app.py, db.py, menu.py, dogrulama.py, schema.sql, test_api.py, test_menu.py
├── frontend/templates/                  # base, index, ingredients, recipe, favorites, menu, 404
├── frontend/static/css/style.css
├── frontend/static/js/                  # api, recipes, ingredients, favorites, recipe_detail, home, menu, ml_ekstra
├── tests/test_uctan_uca.py
├── run_tests.py
├── requirements.txt                     # uygulama ve testler için gereken paketler
└── requirements-dev.txt                 # + veri indirme/hazırlama ve rapor paketleri
```

## Yol Haritası Durumu

- [x] 1. Gereksinimlerin ve veri setinin incelenmesi
- [x] 2. Veri hazırlama ve ön işleme
- [x] 3. KNN öneri modelinin geliştirilmesi ve değerlendirilmesi
- [x] 4. Veritabanı ve backend geliştirme
- [x] 5. Web arayüzü ve entegrasyon
- [x] 6. Test (birim + uçtan uca) ve teslim

## Kaynak

Ethosoft Research, *Turkish Recipe Corpus (TRC)*, Hugging Face, CC BY 4.0. https://huggingface.co/datasets/Ethosoft/Turkish-Recipe-Corpus
