# 🍲 Ne Pişirsem? – Makine Öğrenmesi Destekli Yemek Tarifi Öneri Sistemi

**BM201 İleri Programlama – Grup 3**

Kullanıcının evinde bulunan malzemelere göre yapabileceği yemekleri **KNN (K-Nearest Neighbors)** algoritmasıyla öneren web uygulaması. Tarifler listelenebilir, yemek adına göre aranabilir, kategoriye göre filtrelenebilir; önerilen tariflerde eksik malzemeler ayrıca gösterilir ve tarifler favorilere eklenebilir.

## Ekip ve Modüller

| Üye | Modül | Klasör / Dosyalar | Branch |
|---|---|---|---|
| Kasım Can Yıldırım | Veri hazırlama ve ön işleme | `preprocessing/`, `data/` | `kasim/veri-onisleme` |
| Yunus Emre Sarıbacak | KNN öneri modeli + tarif listeleme/arama JS | `ml/`, `frontend/static/js/recipes.js` | `yunus/knn-model` |
| Mustafa Mert Doğan | Flask backend + SQLite | `backend/` | `mustafa/backend` |
| Tarık Okur | Web arayüzü + Fetch API entegrasyonu | `frontend/templates/`, `css/style.css`, `js/api.js`, `js/ingredients.js` | `tarik/frontend` |

## Teknolojiler

Python · Pandas · NumPy · Scikit-learn · Google Colab · Flask · SQLite · HTML · CSS · JavaScript (Fetch API) · Git/GitHub

## Klasör Yapısı

```
ne-pisirsem/
├── data/
│   ├── raw/sample_recipes.csv        # örnek ham veri (Turkish Recipe Corpus formatında)
│   └── processed/recipes_clean.csv   # ön işleme çıktısı
├── preprocessing/                    # Kasım Can
│   ├── clean_data.py
│   └── test_clean_data.py
├── ml/                               # Yunus Emre
│   ├── knn_prototype.ipynb           # Google Colab prototipi
│   ├── recommender.py                # uygulamada kullanılan KNN modeli
│   └── model/
├── backend/                          # Mustafa Mert
│   ├── app.py                        # Flask sunucusu ve API uç noktaları
│   ├── db.py                         # SQLite işlemleri
│   ├── schema.sql                    # tarif ve favori tabloları
│   └── test_api.py
├── frontend/                         # Tarık (+ Yunus: recipes.js)
│   ├── templates/index.html
│   ├── templates/ingredients.html
│   └── static/{css,js}/
├── requirements.txt
└── README.md
```

## Kurulum ve Çalıştırma

```bash
git clone https://github.com/YunusEmreSrb/ne-pisirsem.git
cd ne-pisirsem
python -m venv venv
# Windows: venv\Scripts\activate    |  Mac/Linux: source venv/bin/activate
pip install -r requirements.txt

python preprocessing/clean_data.py   # 1) veriyi temizle
python ml/recommender.py             # 2) KNN modelini örnek girdilerle dene
python backend/app.py                # 3) uygulamayı başlat → http://127.0.0.1:5000
```

Gerçek veri setiyle çalıştırmak için Turkish Recipe Corpus dosyasını `data/raw/` içine koyup:

```bash
python preprocessing/clean_data.py --input data/raw/<veri_seti_dosyasi>.csv
```

## Testler

```bash
python preprocessing/test_clean_data.py
python backend/test_api.py
```

## API Uç Noktaları

| Metot | Yol | Açıklama |
|---|---|---|
| GET | `/api/recipes?q=&category=&limit=&offset=` | Tarif listeleme, arama, kategori filtresi |
| GET | `/api/recipes/<id>` | Tarif detayı |
| GET | `/api/categories` | Kategori listesi |
| GET | `/api/ingredients` | Tüm malzemeler |
| POST | `/api/recommend` | `{"ingredients": [...], "k": 5}` → KNN önerileri + eksik malzemeler |
| GET / POST | `/api/favorites` | Favorileri listele / `{"recipe_id": 1}` ekle |
| DELETE | `/api/favorites/<id>` | Favoriden çıkar |

## Milestone Durumu

- [x] Proje planlaması, kapsam ve görev dağılımı
- [x] **Kasım Can:** Veri seti okuma, gereksiz sütun temizleme, eksik/yinelenen kayıt filtreleme, malzeme standartlaştırma, örnek temiz çıktı
- [x] **Yunus Emre:** Colab'da malzemeleri vektöre çeviren ilk KNN prototipi + örnek girdilerle test; tarif listeleme ve arama JS fonksiyonları
- [x] **Mustafa Mert:** Flask sunucu yapısı, SQLite tarif/favori tabloları, listeleme ve filtreleme API'leri + örnek isteklerle test
- [x] **Tarık:** Ana sayfa ve malzeme seçme ekranı iskeleti, seçilen malzemeleri tutan ve backend'e Fetch API ile istek gönderen JS
- [x] GitHub deposu, klasör yapısı, kişisel branch'ler ve ilk commit'ler
