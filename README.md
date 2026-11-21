# Onur Tour Online Katalog

Statik sayfa: `index.html` + `style.css` + `app.js`, veri `data/tours.json`. Prex kataloğunun Onur kopyasıdır (kaynak: `Photo_Manager/katalog`); Prex'te sonradan eklenen kurallar bu klasöre de taşınır.

## Güncelleme (her gece, GitHub Actions 04:00 TR)
```
SSL_CERT_FILE=/etc/ssl/cert.pem python3 sync.py && python3 build.py   # yerelde (macOS Python sertifika sorunu için)
```
- `sync.py`: onurtour sitemap'inden yayındaki turların fiyat/tarih/özet bilgisini çeker. Turlar yayınlandıkça katalog kendiliğinden dolar.
- `build.py`: destinasyon/havayolu/etiket türetir, geçmiş tarihleri eler.
- Site `onurtour.com`'a taşınınca: `sync.py` BASE, `app.js` CFG.site ve `brosur/make_brosur.py` SITE değişecek.

## Broşür
`python3 -I brosur/make_brosur.py` (orijinal V1 `brosur/orijinal/` altında, git dışı) -> `public/brosur/`.

## Yayın
Cloudflare Pages (Git bağlı): derleme komutu `./build_site.sh`, çıktı klasörü `public`. Alan adı: `katalog.onurtour.com` (CNAME -> Pages adresi).

## Notlar
- GitHub cron'u gecikebilir (pratikte ~10:00 TR); acil yenileme: `gh workflow run "Katalog verisini güncelle" --repo prextour/onur-katalog`.
- Katalog alt alan adı DNS tarifi (Acentigo DNS'i yönetiyor): `katalog` CNAME -> `<pages-projesi>.pages.dev`, proxy KAPALI; önce Pages'te özel alan adını ekle, kaydı Acentigo'ya ilet, sonra `curl -sI https://katalog.onurtour.com`.
- WhatsApp: app.js `CFG.wa` ve brosur/make_brosur.py `WA` (şu an 905366236687; eski onurtour.com sitesi 905306796687 gösteriyor, doğrulanmalı).
- Renkler/yazı tipi onurtour.com temasından: #1d4a94, #db1f26, Poppins.
