# Kategori Tahmin Modeli – Sonuçlar

Etiketli veri: 52488 tarif → 41990 eğitim / 10498 test (%80/%20, kategorilere göre katmanlı). Kategorisi veri setinde "diğer" olan tarifler eğitime alınmadı.

## Model karşılaştırması

| model                          | özellikler     |   doğruluk |   makro F1 |   ağırlıklı F1 |   eğitim süresi (sn) |
|:-------------------------------|:---------------|-----------:|-----------:|---------------:|---------------------:|
| Kelime kuralları (temel çizgi) | yemek adı      |      0.838 |      0.680 |          0.858 |                0.000 |
| Naive Bayes                    | malzeme + ad   |      0.933 |      0.906 |          0.932 |                1.274 |
| Logistic Regression            | malzeme + ad   |      0.991 |      0.987 |          0.991 |                4.643 |
| Random Forest                  | malzeme + ad   |      0.979 |      0.966 |          0.979 |                3.935 |
| Logistic Regression            | sadece malzeme |      0.772 |      0.667 |          0.782 |                2.814 |

**Seçilen model:** Logistic Regression (en yüksek makro F1).

![Model karşılaştırması](grafikler/kategori_model_karsilastirma.png)

## Logistic Regression – kategori bazında sonuçlar

```
                        precision    recall  f1-score   support

Balık & Deniz Ürünleri       0.99      0.95      0.97       185
          Et Yemekleri       0.99      0.98      0.99      1085
             Hamur İşi       0.99      1.00      0.99      1837
           Kahvaltılık       0.95      1.00      0.98       223
       Pilav & Makarna       0.97      1.00      0.98       252
         Salata & Meze       0.98      1.00      0.99       800
   Sebze & Zeytinyağlı       0.98      1.00      0.99       613
                 Tatlı       1.00      0.99      0.99      4207
       Tavuk Yemekleri       0.99      0.99      0.99       592
                 Çorba       1.00      1.00      1.00       631
                İçecek       1.00      0.99      0.99        73

              accuracy                           0.99     10498
             macro avg       0.98      0.99      0.99     10498
          weighted avg       0.99      0.99      0.99     10498

```

![Karışıklık matrisi](grafikler/kategori_karisiklik_matrisi.png)

## "Diğer" tariflerin sınıflandırılması

Kategorisi olmayan 19268 tariften 9008 tanesi modelle sınıflandırıldı (güven ≥ 0.5); 10260 tanesinde kelime kuralları kullanıldı.

Modelin atadığı kategoriler:

```
Tatlı                     3549
Sebze & Zeytinyağlı       2297
Hamur İşi                 2040
Kahvaltılık                346
Salata & Meze              304
İçecek                     268
Balık & Deniz Ürünleri      91
Et Yemekleri                62
Tavuk Yemekleri             35
Çorba                       11
Pilav & Makarna              5
```

