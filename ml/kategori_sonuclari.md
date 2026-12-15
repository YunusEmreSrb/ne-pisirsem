# Kategori Tahmin Modeli – Sonuçlar

Etiketli veri: 52244 tarif → 41795 eğitim / 10449 test (%80/%20, kategorilere göre katmanlı). Kategorisi veri setinde "diğer" olan tarifler eğitime alınmadı.

## Model karşılaştırması

| model                          | özellikler     |   doğruluk |   makro F1 |   ağırlıklı F1 |   eğitim süresi (sn) |
|:-------------------------------|:---------------|-----------:|-----------:|---------------:|---------------------:|
| Kelime kuralları (temel çizgi) | yemek adı      |      0.832 |      0.671 |          0.855 |                0.000 |
| Naive Bayes                    | malzeme + ad   |      0.930 |      0.903 |          0.929 |                1.151 |
| Logistic Regression            | malzeme + ad   |      0.991 |      0.986 |          0.991 |                4.946 |
| Random Forest                  | malzeme + ad   |      0.981 |      0.968 |          0.981 |                3.720 |
| Logistic Regression            | sadece malzeme |      0.754 |      0.640 |          0.765 |                2.925 |

**Seçilen model:** Logistic Regression (en yüksek makro F1).

![Model karşılaştırması](grafikler/kategori_model_karsilastirma.png)

## Logistic Regression – kategori bazında sonuçlar

```
                        precision    recall  f1-score   support

Balık & Deniz Ürünleri       0.99      0.97      0.98       184
          Et Yemekleri       0.99      0.98      0.99      1080
             Hamur İşi       0.99      0.99      0.99      1831
           Kahvaltılık       0.94      1.00      0.97       219
       Pilav & Makarna       0.97      1.00      0.98       251
         Salata & Meze       0.97      1.00      0.98       797
   Sebze & Zeytinyağlı       0.98      0.99      0.99       610
                 Tatlı       1.00      0.99      1.00      4186
       Tavuk Yemekleri       0.99      0.99      0.99       590
                 Çorba       1.00      1.00      1.00       629
                İçecek       0.99      0.97      0.98        72

              accuracy                           0.99     10449
             macro avg       0.98      0.99      0.99     10449
          weighted avg       0.99      0.99      0.99     10449

```

![Karışıklık matrisi](grafikler/kategori_karisiklik_matrisi.png)

## "Diğer" tariflerin sınıflandırılması

Kategorisi olmayan 19040 tariften 8280 tanesi modelle sınıflandırıldı (güven ≥ 0.5); 10760 tanesinde kelime kuralları kullanıldı.

Modelin atadığı kategoriler:

```
Tatlı                     3118
Sebze & Zeytinyağlı       2228
Hamur İşi                 1941
Kahvaltılık                291
Salata & Meze              274
İçecek                     248
Balık & Deniz Ürünleri      84
Et Yemekleri                52
Tavuk Yemekleri             28
Çorba                       11
Pilav & Makarna              5
```

