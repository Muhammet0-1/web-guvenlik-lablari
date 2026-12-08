# Cache Isolation Lab

[English](README.en.md) · [Gerçek test raporu](TEST_REPORT.md)

**HIT aldık. Peki veri kimin?** ALICE-LAB ve BOB-LAB sentetik seçicileriyle cache anahtarını, istek sırasını ve veri izolasyonunu inceleyen Türkçe yerel eğitim aracı.

## Başlat

Python 3.10+ gerekir. Uygulama ve test istemcisi yalnız Python standart kütüphanesini kullanır. Paket kurulumu yoktur.

```sh
python3 lab.py
```

**http://127.0.0.1:8767** adresini açın. Sayısal adresi kullanın; `localhost` Host doğrulamasını geçmez. Çıkış: Ctrl+C. Port doluysa `python3 lab.py --port 8877` (1024–65535). Bind adresi değiştirilemez: `127.0.0.1`. Windows'ta Python kurulumunuza göre `py lab.py` kullanılabilir; Windows/macOS bu sürümde fiilen test edilmedi.

## Dört model

| Senaryo | Model anahtarı / davranış | Beklenen sonuç |
| --- | --- | --- |
| Hatalı | `/profile` | İlk kullanıcının işareti diğerine HIT ile döner; A→B ve B→A hatalıdır |
| Bağlamlı | `/profile\|user=ALICE-LAB` veya BOB-LAB | Ayrı bölmeler; her kullanıcı kendi verisinde tekrar HIT alır |
| Public katalog | `/catalog`, ortak `PUBLIC-CATALOG` işareti | Ortak HIT beklenir, ihlal değildir |
| No-store | `/profile` için okuma/yazma atlanır | Her istek MISS; model cache kaydı sıfır |

Arayüz; istek sırasını, isteyen seçiciyi, anahtarı, HIT/MISS kararını, **o istekte origin'in ürettiği işareti** ve **dönen işareti** gösterir. HIT'te origin çağrılmaz; origin sütunundaki çizgi bu nedenle vardır. Dönen veri önceki üretimin işaretini taşır. Uyumsuz satırlar vurgulanır. Cache kayıt sayısı ve origin üretim sayısı da görünür.

“Tümünü sıfırla” bütün cache girişlerini, olayları ve sayaçları temizler. Senaryo değişimi de temiz başlangıç yapar. Kullanıcı seçicisinin değişmesi cache'i temizlemez; bu, sıra etkisini gözlemlemek için gereklidir. Tek global model vardır; sekmeler aynı belleği paylaşır. Son 200 olay tutulur; sıra sayacı reset'e kadar artar. Model en fazla iki cache girişi tutar. Disk kaydı yoktur.

## Ne öğretir, ne iddia etmez?

Bu **öğretici bellek içi cache modeli**dir. Gerçek CDN, gerçek kullanıcı hesabı veya kimlik doğrulama sistemi değildir. ALICE-LAB/BOB-LAB seçimi kimlik kanıtı sayılmaz. Tarayıcıya dönen gerçek HTTP yanıtlarının tamamı `Cache-Control: no-store` taşır; arayüzdeki HIT/MISS, Python modelinin kararıdır.

Kullanıcıyı cache anahtarına eklemek bütün yetkilendirmeyi çözmez. Origin'de erişim kontrolü; uygulamaya göre tenant, rol ve izin bağlamı; geçersiz kılma ve saklama politikaları ayrıca tasarlanmalıdır. Bu aracın bağlamlı senaryosu yalnız buradaki sentetik sahiplik ayrımını gösterir.

## Güvenli yerel kapsam

- Sabit loopback bind, tam Host/port eşleşmesi, yabancı/null Origin reddi ve POST'larda zorunlu aynı Origin.
- Yalnız sabit senaryo/kullanıcı değerleri, en fazla 128 bayt istek gövdesi ve izinli statik dosyalar.
- Harici URL/host, tarama, proxy, gerçek hesap, cookie, telemetri veya kalıcı kullanıcı verisi yoktur.
- LAN/İnternet'e açmayın veya tünellemeyin. Tarayıcı güvenliğini ve sandbox'ını kapatmayın. Üretim sunucusu değildir.

## Testler

```sh
python3 -m unittest discover -s tests -v
```

Yerelde kurulu Chromium gerekir. `CHROMIUM_BIN` ile yürütülebilir dosya seçilebilir. Tarayıcı indirilmez, ek Python paketi kurulmaz. Küçük stdlib DevTools istemcisi gerçek UI butonlarını çalıştırır.

Testler modelde ve gerçek Chromium'da A→B ve B→A sıralarını, doğru bölmede tekrarlı HIT'i, public ortak HIT'i, no-store'un saklamamasını ve tam reset'i doğrular. Ek kontroller sabit girişler, Host/Origin, gövde sınırı, 200 olay sınırı ve 390px yatay taşmayı kapsar. Geçici sunucular/tarayıcı profili sonunda kapatılır.

[TEST_REPORT.md](TEST_REPORT.md) yalnız fiilen test edilmiş platformu belirtir. GitHub Actions veya ücretli hizmet yapılandırması yoktur.

MIT License · Copyright 2026 Muhammet0-1.
