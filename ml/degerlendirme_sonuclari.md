# Öneri Modeli (KNN) Değerlendirme Sonuçları

Veri: 71284 tariften 15000 tanesiyle model kuruldu, 300 tarif test edildi. Her tariften malzemelerin bir kısmı rastgele çıkarıldı, kalanlarla öneri istendi; orijinal tarif ilk k öneride ise isabet sayıldı (Hit@k).

## Ayrıntılı sonuçlar

| yöntem           | eldeki malzeme oranı   |   Hit@1 |   Hit@3 |   Hit@5 |   deneme |
|:-----------------|:-----------------------|--------:|--------:|--------:|---------:|
| Kosinüs + ikili  | %80                    |   0.726 |   0.839 |   0.870 |      828 |
| Kosinüs + ikili  | %60                    |   0.452 |   0.600 |   0.680 |      828 |
| Kosinüs + ikili  | %40                    |   0.149 |   0.245 |   0.308 |      828 |
| Kosinüs + TF-IDF | %80                    |   0.655 |   0.780 |   0.810 |      828 |
| Kosinüs + TF-IDF | %60                    |   0.465 |   0.595 |   0.644 |      828 |
| Kosinüs + TF-IDF | %40                    |   0.186 |   0.293 |   0.336 |      828 |
| Jaccard + ikili  | %80                    |   0.726 |   0.833 |   0.873 |      828 |
| Jaccard + ikili  | %60                    |   0.423 |   0.570 |   0.643 |      828 |
| Jaccard + ikili  | %40                    |   0.112 |   0.192 |   0.254 |      828 |

## Yöntem ortalamaları

| yöntem           |   Hit@1 |   Hit@3 |   Hit@5 |
|:-----------------|--------:|--------:|--------:|
| Kosinüs + ikili  |   0.442 |   0.561 |   0.619 |
| Kosinüs + TF-IDF |   0.435 |   0.556 |   0.597 |
| Jaccard + ikili  |   0.420 |   0.532 |   0.590 |

**Seçilen yöntem:** Kosinüs + ikili → `ml/en_iyi_ayarlar.json`

![Yöntem karşılaştırması](grafikler/oneri_yontem_karsilastirma.png)

**TF-IDF neden?** İkili vektörde her malzeme eşit sayılır; TF-IDF'te "un, şeker, yumurta" gibi binlerce tarifte geçen malzemelerin ağırlığı azalır, "safran, enginar" gibi ayırt edici malzemelerin ağırlığı artar.

**Sınırlılık:** Ayrı bir test kümesi yoktur; test edilen tarif modelde dururken, malzemelerinin bir kısmı çıkarılarak aranır. Bu nedenle Hit@k, görülmemiş tarifler için değil, eksik malzemeyle bilinen tarifi geri bulma başarısını ölçer. Veri setinde adı ve malzemeleri neredeyse aynı olan tarifler bulunduğundan, orijinal tarifin yerine bir benzeri öne geçebilir; bu, skorları gerçek öneri kalitesine göre düşük gösterebilir.
