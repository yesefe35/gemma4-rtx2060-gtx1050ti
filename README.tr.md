# RTX 2060 6 GB + GTX 1050 Ti 4 GB üzerinde Gemma 4 26B

[English](README.md) (ayrıntılar ve bütün tablolar orada)

`gemma4:26b-a4b-it-qat` modelini 32K bağlamla iki eski ve farklı ekran kartında çalıştırırken yaptığımız ölçümler. Üç sabit istemde ortalama yazma hızı **35,7 token/sn**. Tek bilgisayarda, az örnekle ölçüldü. Kendi sisteminde yeniden ölç.

**Donanım:** i7-7700K, 32 GB DDR4, RTX 2060 (PCIe 3.0 x8), GTX 1050 Ti (PCIe 3.0 x2), Ubuntu 24.04, Ollama 0.40.25.

## Özet

| Konu | Önce | Sonra |
|---|---|---|
| Yeni kod yazma hızı | 20,2 token/sn | 34,6 token/sn |
| MTP taslak ayarı (ayrı istemler) | 32,5 token/sn | 35,7 token/sn |
| 18 zor kod sorusu, tam çözülen | 12 | 14 |
| Aynı sorularda kalan hatalı kontrol | 17 | 7 |
| Hiç görülmemiş 10 hesap sorusu | 9 | 10 |
| Uzun sohbette eski bilgiyi bulma (13 soru) | 5,3 | 12,7 |

## Neler işe yaradı

- **Yerleşim:** Yoğun katmanlar RTX 2060'ta. Uzmanlar 2060, GTX 1050 Ti ve işlemci arasında bölünüyor. 1050 Ti kendi uzmanlarını yerinde hesapladığı için yavaş x2 hattı sorun olmuyor.
- **MTP:** `--spec-draft-n-max 4 --spec-draft-p-min 0.9`. Uzun taslak yalnız yüksek `p-min` ile kazandırıyor.
- **Kod:** İki bağımsız çözümü karşılaştırmak ve tekrar, eksik ad, tanımsız ad gibi hataları programla yakalamak.
- **Hesap:** Sonucu ayrıca küçük bir programla doğrulamak.
- **Hafıza:** Eski mesajları modele özetletmek, soruyla ilgili parçaları arşivden aynen getirmek.

## Kullanabileceğin araçlar

Hepsi yalnız Python'un kendi kütüphanesini kullanır, `code/` klasöründedir:

- `bench_speed.py`: Ayarları aynı üç istemle karşılaştırır.
- `gemma_raw_prompt.py`: Yarım kalan cevabı sürdürür, fazla uzayan düşünmeyi düzgün kapatır.
- `chat_memory.py`: Uzun sohbet için özet istemi ve arşiv araması.
- `static_checks.py`: Tekrarlanan kodu, eksik ve tanımsız adları yakalar.
- `token_estimate.py`: Gemma'nın token sayısını tahmin eder.

Karşılaştığımız tuzaklar: [docs/lessons.md](docs/lessons.md) (İngilizce).

## Bilinen sınırlar

- Kod denetimi yavaşlatıyor: ortanca süre 30 saniyeden 114 saniyeye, en uzun soru 776 saniyeye çıktı.
- Denetimler aynı 18 sorudaki hatalara bakılarak yazıldı. Bu yüzden 14/18 sonucu iyimser olabilir.
- Uzun tabloda tek satır bulma ve satranç gibi çok kurallı işler hâlâ yanılabiliyor.

**Lisans:** Kod MIT, metin ve veriler CC BY 4.0. Model dosyası içermez.
