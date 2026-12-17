# Kategori Tahmin Modeli – Sonuçlar

Etiketli veri: 52244 tarif → 41795 eğitim / 10449 test (%80/%20, kategorilere göre katmanlı). Kategorisi veri setinde "diğer" olan tarifler eğitime alınmadı.

## Model karşılaştırması

| model                          | özellikler     |   doğruluk |   makro F1 |   ağırlıklı F1 |   eğitim süresi (sn) |
|:-------------------------------|:---------------|-----------:|-----------:|---------------:|---------------------:|
| Kelime kuralları (temel çizgi) | yemek adı      |      0.832 |      0.671 |          0.855 |                0.000 |
| Naive Bayes                    | malzeme + ad   |      0.930 |      0.904 |          0.929 |                1.211 |
| Logistic Regression            | malzeme + ad   |      0.990 |      0.985 |          0.990 |                4.663 |
| Random Forest                  | malzeme + ad   |      0.981 |      0.968 |          0.981 |                4.441 |
| Logistic Regression            | sadece malzeme |      0.756 |      0.643 |          0.766 |                2.998 |

**Seçilen model:** Logistic Regression (en yüksek makro F1).

![Model karşılaştırması](grafikler/kategori_model_karsilastirma.png)

## Logistic Regression – kategori bazında sonuçlar

```
                        precision    recall  f1-score   support

Balık & Deniz Ürünleri       0.99      0.97      0.98       184
          Et Yemekleri       0.99      0.98      0.99      1080
             Hamur İşi       0.99      0.99      0.99      1831
           Kahvaltılık       0.93      1.00      0.96       219
       Pilav & Makarna       0.97      1.00      0.98       251
         Salata & Meze       0.97      1.00      0.98       797
   Sebze & Zeytinyağlı       0.98      0.99      0.98       610
                 Tatlı       1.00      0.99      0.99      4186
       Tavuk Yemekleri       0.99      0.99      0.99       590
                 Çorba       1.00      1.00      1.00       629
                İçecek       0.97      0.97      0.97        72

              accuracy                           0.99     10449
             macro avg       0.98      0.99      0.98     10449
          weighted avg       0.99      0.99      0.99     10449

```

![Karışıklık matrisi](grafikler/kategori_karisiklik_matrisi.png)

## "Diğer" tariflerin sınıflandırılması

Kategorisi olmayan 19040 tariften 8377 tanesi modelle sınıflandırıldı (güven ≥ 0.5); 10663 tanesinde kelime kuralları kullanıldı.

Modelin atadığı kategoriler:

```
Tatlı                     3211
Sebze & Zeytinyağlı       2234
Hamur İşi                 1971
Salata & Meze              294
Kahvaltılık                255
İçecek                     238
Balık & Deniz Ürünleri      81
Et Yemekleri                51
Tavuk Yemekleri             27
Çorba                       10
Pilav & Makarna              5
```

