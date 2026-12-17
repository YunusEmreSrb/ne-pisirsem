# Öneri Modeli (KNN) Değerlendirme Sonuçları

Veri: 71644 tariften 15000 tanesiyle model kuruldu, 300 tarif test edildi. Her tariften malzemelerin bir kısmı rastgele çıkarıldı, kalanlarla öneri istendi; orijinal tarif ilk k öneride ise isabet sayıldı (Hit@k).

## Ayrıntılı sonuçlar

| yöntem           | eldeki malzeme oranı   |   Hit@1 |   Hit@3 |   Hit@5 |   deneme |
|:-----------------|:-----------------------|--------:|--------:|--------:|---------:|
| Kosinüs + ikili  | %80                    |   0.710 |   0.787 |   0.818 |      840 |
| Kosinüs + ikili  | %60                    |   0.464 |   0.601 |   0.661 |      840 |
| Kosinüs + ikili  | %40                    |   0.126 |   0.265 |   0.342 |      840 |
| Kosinüs + TF-IDF | %80                    |   0.668 |   0.749 |   0.780 |      840 |
| Kosinüs + TF-IDF | %60                    |   0.457 |   0.564 |   0.626 |      840 |
| Kosinüs + TF-IDF | %40                    |   0.190 |   0.308 |   0.382 |      840 |
| Jaccard + ikili  | %80                    |   0.713 |   0.788 |   0.815 |      840 |
| Jaccard + ikili  | %60                    |   0.430 |   0.576 |   0.638 |      840 |
| Jaccard + ikili  | %40                    |   0.102 |   0.215 |   0.282 |      840 |

## Yöntem ortalamaları

| yöntem           |   Hit@1 |   Hit@3 |   Hit@5 |
|:-----------------|--------:|--------:|--------:|
| Kosinüs + ikili  |   0.433 |   0.551 |   0.607 |
| Kosinüs + TF-IDF |   0.438 |   0.540 |   0.596 |
| Jaccard + ikili  |   0.415 |   0.526 |   0.578 |

**Seçilen yöntem:** Kosinüs + ikili → `ml/en_iyi_ayarlar.json`

![Yöntem karşılaştırması](grafikler/oneri_yontem_karsilastirma.png)

**TF-IDF neden?** İkili vektörde her malzeme eşit sayılır; TF-IDF'te "un, şeker, yumurta" gibi binlerce tarifte geçen malzemelerin ağırlığı azalır, "safran, enginar" gibi ayırt edici malzemelerin ağırlığı artar.

**Sınırlılık:** Ayrı bir test kümesi yoktur; test edilen tarif modelde dururken, malzemelerinin bir kısmı çıkarılarak aranır. Bu nedenle Hit@k, görülmemiş tarifler için değil, eksik malzemeyle bilinen tarifi geri bulma başarısını ölçer. Veri setinde adı ve malzemeleri neredeyse aynı olan tarifler bulunduğundan, orijinal tarifin yerine bir benzeri öne geçebilir; bu, skorları gerçek öneri kalitesine göre düşük gösterebilir.
