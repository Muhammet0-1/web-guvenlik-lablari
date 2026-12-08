# Gerçek test raporu / Actual test report

Tarih: 2026-10-19. CachyOS Linux; Python 3.14.8; Chromium 154.0.8037.97 (Arch Linux), headless. Tarayıcı güvenliği/sandbox kapatılmadı. Yeni geçici profil ve gerçek loopback HTTP sunucusu kullanıldı. CORS laboratuvarının testleri tamamlandıktan sonra çalıştırıldı; ağır testler paralel yürütülmedi.

Komut: `python3 -m unittest discover -s tests -v`.

**3 test grubu geçti:** HTTP korumaları/reset, gerçek Chromium UI, bellek modeli.

Gerçek tarayıcıda dört senaryo hem A→B→A→B hem B→A→B→A sırasında çalıştırıldı: toplam 32 istek, her senaryodan sonra 8 tam reset.

| Model | Gözlenen sonuç |
| --- | --- |
| Yalnız yol | Her iki sırada ikinci kullanıcı ilk kullanıcının işaretini HIT ile aldı; ihlal işaretlendi |
| Kullanıcı bağlamı | İlk iki istek ayrı MISS; sonraki ikisi kendi bölmesinde doğru HIT, iki cache girişi |
| Public katalog | Bir MISS sonrası ortak HIT; PUBLIC-CATALOG döndü, ihlal oluşmadı |
| No-store | Tüm istekler MISS; doğru kullanıcı işareti origin'den üretildi; cache girişi sıfır |
| Reset | Bütün olaylar, girişler, sıra ve origin sayaçları sıfırlandı; UI tablosu boşaldı |

HIT'lerde o istekte origin üretimi olmadığı, isteklerin 1–4 sırasıyla gösterildiği, 390px viewport'ta belgenin yatay taşmadığı doğrulandı. Mobil tablo kendi içinde yatay kayar. Bu gerçek cihaz testi değildir.

Model testleri ayrıca son 200 olay sınırını, senaryo değişiminde temiz başlangıcı, bilinmeyen kullanıcı/senaryo reddini ve no-store'un tekrarlarda saklamadığını doğruladı. HTTP testleri loopback bind, yanlış Host 421, yabancı/null Origin 403, Origin'siz POST 403, bilinmeyen enum/gövde biçimi/büyük gövde 400, izin verilmeyen dosya yolu 404 ve gerçek HTTP yanıtlardaki no-store başlığını doğruladı.

Sınırlar: yalnız bu Linux/Chromium ortamı fiilen test edildi. Windows, macOS, Firefox, Safari, diğer Chromium sürümleri ve gerçek CDN davranışı için sonuç iddiası yoktur. Bu testler bir yetkilendirme veya genel güvenlik garantisi vermez. Test sunucusu ve Chromium süreçleri sonunda durduruldu.

English: All three groups passed, including 32 real browser requests in both selector orders and eight complete resets. The tested system is a synthetic in-memory model, not a CDN or authentication implementation. Other platforms, browsers and real mobile devices were not tested.
