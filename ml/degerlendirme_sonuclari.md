# Öneri Modeli (KNN) Değerlendirme Sonuçları

Veri: 71756 tariften 15000 tanesiyle model kuruldu, 300 tarif test edildi. Her tariften malzemelerin bir kısmı rastgele çıkarıldı, kalanlarla öneri istendi; orijinal tarif ilk k öneride ise isabet sayıldı (Hit@k).

## Ayrıntılı sonuçlar

| yöntem           | eldeki malzeme oranı   |   Hit@1 |   Hit@3 |   Hit@5 |   deneme |
|:-----------------|:-----------------------|--------:|--------:|--------:|---------:|
| Kosinüs + ikili  | %80                    |   0.720 |   0.812 |   0.841 |      819 |
| Kosinüs + ikili  | %60                    |   0.444 |   0.591 |   0.650 |      819 |
| Kosinüs + ikili  | %40                    |   0.139 |   0.236 |   0.294 |      819 |
| Kosinüs + TF-IDF | %80                    |   0.651 |   0.747 |   0.784 |      819 |
| Kosinüs + TF-IDF | %60                    |   0.422 |   0.549 |   0.604 |      819 |
| Kosinüs + TF-IDF | %40                    |   0.153 |   0.260 |   0.309 |      819 |
| Jaccard + ikili  | %80                    |   0.720 |   0.812 |   0.838 |      819 |
| Jaccard + ikili  | %60                    |   0.419 |   0.568 |   0.624 |      819 |
| Jaccard + ikili  | %40                    |   0.110 |   0.197 |   0.245 |      819 |

## Yöntem ortalamaları

| yöntem           |   Hit@1 |   Hit@3 |   Hit@5 |
|:-----------------|--------:|--------:|--------:|
| Kosinüs + ikili  |   0.434 |   0.546 |   0.595 |
| Kosinüs + TF-IDF |   0.409 |   0.519 |   0.566 |
| Jaccard + ikili  |   0.416 |   0.526 |   0.569 |

**Seçilen yöntem:** Kosinüs + ikili → `ml/en_iyi_ayarlar.json`

![Yöntem karşılaştırması](grafikler/oneri_yontem_karsilastirma.png)

**TF-IDF neden?** İkili vektörde her malzeme eşit sayılır; TF-IDF'te "un, şeker, yumurta" gibi binlerce tarifte geçen malzemelerin ağırlığı azalır, "safran, enginar" gibi ayırt edici malzemelerin ağırlığı artar.

**Sınırlılık:** Ayrı bir test kümesi yoktur; test edilen tarif modelde dururken, malzemelerinin bir kısmı çıkarılarak aranır. Bu nedenle Hit@k, görülmemiş tarifler için değil, eksik malzemeyle bilinen tarifi geri bulma başarısını ölçer. Veri setinde adı ve malzemeleri neredeyse aynı olan tarifler bulunduğundan, orijinal tarifin yerine bir benzeri öne geçebilir; bu, skorları gerçek öneri kalitesine göre düşük gösterebilir.
