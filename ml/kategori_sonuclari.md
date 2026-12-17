# Kategori Tahmin Modeli – Sonuçlar

Etiketli veri: 52430 tarif → 41944 eğitim / 10486 test (%80/%20, kategorilere göre katmanlı). Kategorisi veri setinde "diğer" olan tarifler eğitime alınmadı.

## Model karşılaştırması

| model                          | özellikler     |   doğruluk |   makro F1 |   ağırlıklı F1 |   eğitim süresi (sn) |
|:-------------------------------|:---------------|-----------:|-----------:|---------------:|---------------------:|
| Kelime kuralları (temel çizgi) | yemek adı      |      0.840 |      0.679 |          0.861 |                0.000 |
| Naive Bayes                    | malzeme + ad   |      0.931 |      0.898 |          0.930 |                1.289 |
| Logistic Regression            | malzeme + ad   |      0.990 |      0.984 |          0.990 |                4.407 |
| Random Forest                  | malzeme + ad   |      0.979 |      0.964 |          0.979 |                4.952 |
| Logistic Regression            | sadece malzeme |      0.758 |      0.647 |          0.770 |                2.634 |

**Seçilen model:** Logistic Regression (en yüksek makro F1).

![Model karşılaştırması](grafikler/kategori_model_karsilastirma.png)

## Logistic Regression – kategori bazında sonuçlar

```
                        precision    recall  f1-score   support

Balık & Deniz Ürünleri       0.98      0.95      0.96       185
          Et Yemekleri       0.99      0.99      0.99      1084
             Hamur İşi       0.99      0.99      0.99      1835
           Kahvaltılık       0.96      0.99      0.97       222
       Pilav & Makarna       0.94      1.00      0.97       251
         Salata & Meze       0.97      1.00      0.99       800
   Sebze & Zeytinyağlı       0.98      1.00      0.99       613
                 Tatlı       1.00      0.99      0.99      4202
       Tavuk Yemekleri       0.99      0.98      0.99       591
                 Çorba       1.00      1.00      1.00       630
                İçecek       0.97      1.00      0.99        73

              accuracy                           0.99     10486
             macro avg       0.98      0.99      0.98     10486
          weighted avg       0.99      0.99      0.99     10486

```

![Karışıklık matrisi](grafikler/kategori_karisiklik_matrisi.png)

## "Diğer" tariflerin sınıflandırılması

Kategorisi olmayan 19214 tariften 8573 tanesi modelle sınıflandırıldı (güven ≥ 0.5); 10641 tanesinde kelime kuralları kullanıldı.

Modelin atadığı kategoriler:

```
Tatlı                     3104
Sebze & Zeytinyağlı       2301
Hamur İşi                 2066
Kahvaltılık                318
İçecek                     316
Salata & Meze              292
Balık & Deniz Ürünleri      80
Et Yemekleri                50
Tavuk Yemekleri             30
Çorba                       11
Pilav & Makarna              5
```

