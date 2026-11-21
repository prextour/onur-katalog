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
