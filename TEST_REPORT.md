# Gerçek test raporu / Actual test report

Tarih: 2026-10-19. Ortam: CachyOS Linux, Python 3.14.8, Chromium 154.0.8037.97 (Arch Linux), headless. Tarayıcı güvenliği ve sandbox kapatılmadı. Gerçek loopback HTTP sunucuları ve yeni geçici Chromium profili kullanıldı. Curl sonucu tarayıcı kanıtı olarak kullanılmadı.

Komut: `python3 -m unittest discover -s tests -v`.

Sonuç: **2 test grubu geçti.** Chromium grubunda her senaryo üç kez, toplam 12 UI/Fetch denemesi yürütüldü.

| Senaryo | Üç turda gözlenen metotlar | Gövde |
| --- | --- | --- |
| simple | GET | Okunamadı |
| denied | OPTIONS; PATCH yok | Okunamadı |
| allowed | OPTIONS → PATCH | SYNTHETIC-LAB okundu |
| missing | OPTIONS → PATCH | Okunamadı |

Her denemenin kimliği benzersizdi; güncel sunucu kaydı yalnız o kimliğin olaylarını içerdi. Eski log kimliği 404, eski API denemesi 409 verdi. İzinli yanıtta dönen kimlik güncel denemeyle eşleşti. 390px viewport'ta yatay taşma bulunmadı.

HTTP kontrolleri: iki sunucunun da `127.0.0.1` bind adresi; geçersiz Host 421; yabancı ve null Origin 403; Origin'siz start 403; bilinmeyen senaryo, büyük gövde 400; izin verilmeyen dosya yolu 404; geçersiz API rotası 403.

Doğrulama sınırı: yalnız bu Linux/Chromium ortamı fiilen çalıştırıldı. Windows, macOS, Firefox, Safari, diğer Chromium sürümleri ve internete açık kullanım için başarı iddiası yoktur. 390px kontrolü gerçek mobil cihaz testi değildir. Bu sonuç genel güvenlik garantisi değildir. Test süreçleri kapanışta durdurulur.

English: Both test groups passed on the platform above, including 12 real browser runs. Windows/macOS, other browsers and real mobile devices were not tested. The results are educational evidence, not a general security guarantee.
