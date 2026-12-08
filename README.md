# Web Güvenlik Lablari

[![CI](https://github.com/Muhammet0-1/web-guvenlik-lablari/actions/workflows/ci.yml/badge.svg)](https://github.com/Muhammet0-1/web-guvenlik-lablari/actions/workflows/ci.yml)

[English](#english)

Web güvenliğindeki kafa karıştıran kavramları **gerçek tarayıcı davranışıyla** gösteren, yalnız `127.0.0.1` üzerinde çalışan Türkçe eğitim laboratuvarları. Paket kurulumu yok; Python standart kütüphanesi yeter. Veriler sentetiktir, hiçbir dış hedefe istek gönderilmez.

| Lab | Cevapladığı soru | Başlat |
| --- | --- | --- |
| [CORS](labs/cors) | İstek sunucuya ulaştı mı? JavaScript yanıtı okuyabildi mi? Bu ikisi neden aynı şey değil? | `cd labs/cors && python3 lab.py` → http://127.0.0.1:8765 |
| [Cache izolasyonu](labs/cache-isolation) | Önbellekten HIT aldık. Peki dönen veri kimin? | `cd labs/cache-isolation && python3 lab.py` → http://127.0.0.1:8767 |

Python 3.10+ gerekir. Doğrulanan ortam Linux ve Chromium'dur; Windows/macOS test edilmedi. Her labın kendi README'si senaryoları, sınırları ve test raporunu içerir.

**Konunun teorisi:** Bu lablar [PortSwigger Türkçe notlarıyla](https://github.com/Muhammet0-1/PortSwigger-Turkce-Notlar) birlikte okunacak şekilde hazırlandı ([sitede oku](https://lordms.net/tr/portswigger/)).

## Testler

Her push'ta GitHub Actions iki labı da gerçek bir headless Chrome ile test eder. Yerelde:

```sh
cd labs/cors && python3 -B -m unittest discover -s tests -v
```

Chromium yolu bulunamazsa `CHROMIUM_BIN` ortam değişkeniyle verilir.

## Lisans

Her lab kendi klasöründeki `LICENSE` dosyasıyla MIT lisanslıdır. Labların kapsamını ve doğrulamasını Muhammet Sarıdoğan (LordMS) yaptı; geliştirmede yapay zekâ desteği kullanıldı.

---

## English

Loopback-only teaching labs (Turkish UI) that show confusing web security concepts with real browser behaviour: **CORS** (did the request reach the server vs. could JavaScript read the response) and **cache isolation** (a cache HIT, but whose data?). Standard-library Python, synthetic data, no external requests. Each lab is MIT-licensed; see its folder.
