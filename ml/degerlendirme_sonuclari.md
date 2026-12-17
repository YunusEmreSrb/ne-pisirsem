# Öneri Modeli (KNN) Değerlendirme Sonuçları

Veri: 71755 tariften 15000 tanesiyle model kuruldu, 300 tarif test edildi. Her tariften malzemelerin bir kısmı rastgele çıkarıldı, kalanlarla öneri istendi; orijinal tarif ilk k öneride ise isabet sayıldı (Hit@k).

## Ayrıntılı sonuçlar

| yöntem           | eldeki malzeme oranı   |   Hit@1 |   Hit@3 |   Hit@5 |   deneme |
|:-----------------|:-----------------------|--------:|--------:|--------:|---------:|
| Kosinüs + ikili  | %80                    |   0.711 |   0.815 |   0.852 |      837 |
| Kosinüs + ikili  | %60                    |   0.471 |   0.596 |   0.650 |      837 |
| Kosinüs + ikili  | %40                    |   0.154 |   0.272 |   0.339 |      837 |
| Kosinüs + TF-IDF | %80                    |   0.670 |   0.763 |   0.809 |      837 |
| Kosinüs + TF-IDF | %60                    |   0.432 |   0.558 |   0.615 |      837 |
| Kosinüs + TF-IDF | %40                    |   0.194 |   0.290 |   0.348 |      837 |
| Jaccard + ikili  | %80                    |   0.716 |   0.821 |   0.852 |      837 |
| Jaccard + ikili  | %60                    |   0.442 |   0.575 |   0.621 |      837 |
| Jaccard + ikili  | %40                    |   0.104 |   0.215 |   0.269 |      837 |

## Yöntem ortalamaları

| yöntem           |   Hit@1 |   Hit@3 |   Hit@5 |
|:-----------------|--------:|--------:|--------:|
| Kosinüs + ikili  |   0.445 |   0.561 |   0.614 |
| Kosinüs + TF-IDF |   0.432 |   0.537 |   0.591 |
| Jaccard + ikili  |   0.421 |   0.537 |   0.581 |

**Seçilen yöntem:** Kosinüs + ikili → `ml/en_iyi_ayarlar.json`

![Yöntem karşılaştırması](grafikler/oneri_yontem_karsilastirma.png)

**TF-IDF neden?** İkili vektörde her malzeme eşit sayılır; TF-IDF'te "un, şeker, yumurta" gibi binlerce tarifte geçen malzemelerin ağırlığı azalır, "safran, enginar" gibi ayırt edici malzemelerin ağırlığı artar.

**Sınırlılık:** Ayrı bir test kümesi yoktur; test edilen tarif modelde dururken, malzemelerinin bir kısmı çıkarılarak aranır. Bu nedenle Hit@k, görülmemiş tarifler için değil, eksik malzemeyle bilinen tarifi geri bulma başarısını ölçer. Veri setinde adı ve malzemeleri neredeyse aynı olan tarifler bulunduğundan, orijinal tarifin yerine bir benzeri öne geçebilir; bu, skorları gerçek öneri kalitesine göre düşük gösterebilir.
