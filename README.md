# CORS Local Lab

[English](README.en.md) · [Gerçek test raporu](TEST_REPORT.md)

**İstek sunucuya ulaştı mı? JavaScript yanıtı okuyabildi mi?** Bu iki soruyu gerçek tarayıcı davranışıyla ayrı ayrı gösteren, yalnız loopback üzerinde çalışan Türkçe eğitim laboratuvarı.

## Başlat

Python 3.10+ gerekir. Uygulama ve test istemcisi yalnız Python standart kütüphanesini kullanır; paket kurulumu yoktur.

```sh
python3 lab.py
```

Tarayıcıda **http://127.0.0.1:8765** açın. Windows'ta kurulumunuza göre `py lab.py` kullanabilirsiniz; Windows ve macOS bu sürümde fiilen test edilmedi. `localhost` yerine verilen sayısal adresi kullanın. Çıkış: Ctrl+C.

Dolu portlar için: `python3 lab.py --ui-port 8875 --api-port 8876`. İki farklı 1024–65535 portu gerekir. Bind adresi değiştirilemez: `127.0.0.1`.

## Dört deney

| Senaryo | Sunucunun gerçekten aldığı | JavaScript gövdeyi okur mu? |
| --- | --- | --- |
| İzinsiz basit GET | GET | Hayır |
| Reddedilen PATCH preflight | OPTIONS; PATCH gönderilmez | Hayır |
| İzinli preflight ve son yanıt | OPTIONS → PATCH | Evet |
| Preflight izinli, son yanıtta CORS başlığı eksik | OPTIONS → PATCH | Hayır |

Fetch hatası tek başına istek ulaştı/ulaşmadı kanıtı değildir. Sağdaki kayıt doğrudan Python API sunucusunun aldığı metotlardan üretilir. Kayıt alınamazsa arayüz bunu tamamlanmış bir deney gibi göstermez.

Her çalıştırma kriptografik rastgele kimlik, yeni hedef yolu ve temiz olay listesi üretir. `Access-Control-Max-Age: 0` ve `Cache-Control: no-store` kullanılır. Tek aktif deney vardır; ikinci sekmede yeni deney açmak öncekinin kaydını geçersiz kılar. Kayıtlar yalnız bellektedir; terminale istek kaydı yazılmaz.

## Sınırlar ve güvenlik

- UI ve API iki ayrı port/origin üzerinde gerçek HTTP sunucularıdır. Her ikisi yalnız loopback'e bağlanır.
- Host başlığı tam sayısal loopback adresi/portuyla eşleşmelidir. Yabancı ve `null` Origin reddedilir. Durum değiştiren UI isteğinde Origin zorunludur; API yalnız UI origin'ini kabul eder.
- Yalnız sabit senaryolar ve sentetik `SYNTHETIC-LAB` verisi vardır. Harici URL/host girişi, tarama, proxy, kullanıcı hesabı veya telemetri yoktur.
- Cookie, CSRF ve kimlik doğrulama kapsam dışıdır. CORS bir yetkilendirme mekanizması değildir. Sunucuya ulaşan bir istek ile gövdenin JavaScript'e açılması ayrı şeylerdir.
- Tarayıcı güvenliğini veya sandbox'ını kapatmayın. LAN/İnternet'e yayınlamayın, tünel açmayın. Bu yerel eğitim sunucusudur; üretim hizmeti değildir.

## Otomatik doğrulama

Yerelde kurulu Chromium gerekir. Testler tarayıcı indirmez; paket gerektirmeyen küçük bir DevTools istemcisi kullanır. Gerekirse `CHROMIUM_BIN` ile Chromium yürütülebilir dosyasını belirtin.

```sh
python3 -m unittest discover -s tests -v
```

Gerçek UI butonu ve Fetch üzerinden dört senaryo üç kez çalıştırılır. Metot sırası, okunabilirlik, sentetik gövde, benzersiz kimlik, eski kayıt reddi ve 390px yatay taşma kontrol edilir. Ek HTTP testleri Host/Origin, gövde sınırı ve sabit rota kontrollerini kapsar. Testler geçici loopback portlarını ve yeni Chromium profilini kullanır; süreçleri sonunda kapatır. Test profiline tarayıcı hesabı eklenmez.

Ayrıntılar ve doğrulanmış ortam sınırları: [TEST_REPORT.md](TEST_REPORT.md). GitHub Actions veya ücretli hizmet yapılandırması içermez.

## Dosyalar

`lab.py`: iki sunucu ve bellek kaydı. `static/`: arayüz. `tests/`: stdlib HTTP ve gerçek Chromium testleri. MIT lisanslıdır; copyright 2026 Muhammet0-1.
