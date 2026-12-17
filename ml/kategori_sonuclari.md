# Kategori Tahmin Modeli – Sonuçlar

Etiketli veri: 52487 tarif → 41989 eğitim / 10498 test (%80/%20, kategorilere göre katmanlı). Kategorisi veri setinde "diğer" olan tarifler eğitime alınmadı.

## Model karşılaştırması

| model                          | özellikler     |   doğruluk |   makro F1 |   ağırlıklı F1 |   eğitim süresi (sn) |
|:-------------------------------|:---------------|-----------:|-----------:|---------------:|---------------------:|
| Kelime kuralları (temel çizgi) | yemek adı      |      0.838 |      0.680 |          0.859 |                0.000 |
| Naive Bayes                    | malzeme + ad   |      0.933 |      0.906 |          0.932 |                1.345 |
| Logistic Regression            | malzeme + ad   |      0.992 |      0.988 |          0.992 |                4.970 |
| Random Forest                  | malzeme + ad   |      0.978 |      0.964 |          0.978 |                4.527 |
| Logistic Regression            | sadece malzeme |      0.771 |      0.666 |          0.781 |                2.915 |

**Seçilen model:** Logistic Regression (en yüksek makro F1).

![Model karşılaştırması](grafikler/kategori_model_karsilastirma.png)

## Logistic Regression – kategori bazında sonuçlar

```
                        precision    recall  f1-score   support

Balık & Deniz Ürünleri       0.99      0.95      0.97       185
          Et Yemekleri       0.99      0.99      0.99      1085
             Hamur İşi       0.99      1.00      0.99      1837
           Kahvaltılık       0.96      1.00      0.98       223
       Pilav & Makarna       0.98      1.00      0.99       252
         Salata & Meze       0.98      1.00      0.99       800
   Sebze & Zeytinyağlı       0.98      1.00      0.99       613
                 Tatlı       1.00      0.99      0.99      4207
       Tavuk Yemekleri       0.99      0.99      0.99       592
                 Çorba       1.00      1.00      1.00       631
                İçecek       1.00      0.99      0.99        73

              accuracy                           0.99     10498
             macro avg       0.99      0.99      0.99     10498
          weighted avg       0.99      0.99      0.99     10498

```

![Karışıklık matrisi](grafikler/kategori_karisiklik_matrisi.png)

## "Diğer" tariflerin sınıflandırılması

Kategorisi olmayan 19268 tariften 8853 tanesi modelle sınıflandırıldı (güven ≥ 0.5); 10415 tanesinde kelime kuralları kullanıldı.

Modelin atadığı kategoriler:

```
Tatlı                     3336
Sebze & Zeytinyağlı       2340
Hamur İşi                 2105
Salata & Meze              299
İçecek                     292
Kahvaltılık                292
Balık & Deniz Ürünleri      83
Et Yemekleri                56
Tavuk Yemekleri             34
Çorba                       11
Pilav & Makarna              5
```

