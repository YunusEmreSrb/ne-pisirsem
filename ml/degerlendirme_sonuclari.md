# Öneri Modeli (KNN) Değerlendirme Sonuçları

Veri: 71284 tariften 15000 tanesiyle model kuruldu, 300 tarif test edildi. Her tariften malzemelerin bir kısmı rastgele çıkarıldı, kalanlarla öneri istendi; orijinal tarif ilk k öneride ise isabet sayıldı (Hit@k).

## Ayrıntılı sonuçlar

| yöntem           | eldeki malzeme oranı   |   Hit@1 |   Hit@3 |   Hit@5 |   deneme |
|:-----------------|:-----------------------|--------:|--------:|--------:|---------:|
| Kosinüs + ikili  | %80                    |   0.733 |   0.831 |   0.866 |      828 |
| Kosinüs + ikili  | %60                    |   0.448 |   0.592 |   0.673 |      828 |
| Kosinüs + ikili  | %40                    |   0.150 |   0.243 |   0.310 |      828 |
| Kosinüs + TF-IDF | %80                    |   0.651 |   0.775 |   0.812 |      828 |
| Kosinüs + TF-IDF | %60                    |   0.466 |   0.594 |   0.644 |      828 |
| Kosinüs + TF-IDF | %40                    |   0.185 |   0.293 |   0.338 |      828 |
| Jaccard + ikili  | %80                    |   0.719 |   0.835 |   0.868 |      828 |
| Jaccard + ikili  | %60                    |   0.420 |   0.562 |   0.645 |      828 |
| Jaccard + ikili  | %40                    |   0.111 |   0.191 |   0.255 |      828 |

## Yöntem ortalamaları

| yöntem           |   Hit@1 |   Hit@3 |   Hit@5 |
|:-----------------|--------:|--------:|--------:|
| Kosinüs + ikili  |   0.444 |   0.555 |   0.616 |
| Kosinüs + TF-IDF |   0.434 |   0.554 |   0.598 |
| Jaccard + ikili  |   0.417 |   0.529 |   0.589 |

**Seçilen yöntem:** Kosinüs + ikili → `ml/en_iyi_ayarlar.json`

![Yöntem karşılaştırması](grafikler/oneri_yontem_karsilastirma.png)

**TF-IDF neden?** İkili vektörde her malzeme eşit sayılır; TF-IDF'te "un, şeker, yumurta" gibi binlerce tarifte geçen malzemelerin ağırlığı azalır, "safran, enginar" gibi ayırt edici malzemelerin ağırlığı artar.
