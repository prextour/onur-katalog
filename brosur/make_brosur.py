#!/usr/bin/env python3
"""Onur Tour broşürü: orijinal V1 (prexmice.com/.../ONURTOUR-BROSUR.html) -> V2.
Çıktı: ../public/brosur/index.html (+ img/) ve tek dosyalık çevrimdışı sürüm.
Çalıştır: python3 -I make_brosur.py   (cwebp gerekir: brew install webp)
Kurallar Prex broşüründen taşındı: sabit fiyat yok, sahte/doğrulanamayan yorum ve blog yok,
bağlantılar gerçek sayfalara gider, e-posta info@onurtour.com."""
import re, urllib.parse, hashlib, base64, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "orijinal" / "ONURTOUR-BROSUR-V1-orijinal.html"
OUT = HERE / "ONURTOUR-BROSUR-V3.html"
PUBLIC = HERE.parent / "public" / "brosur" / "index.html"
WEBP = HERE / "webp"

CAT = "https://katalog.onurtour.com/"
MAIL = "info@onurtour.com"
# Site onurtour.com'a taşınınca yalnız bu satır değişir: "https://www.onurtour.com/"
SITE = "https://onurtour.acentigo.com/"
YD = SITE + "turlar/yurtdisi-turlar/"
AVRUPA = YD + "avrupa"
UZAKDOGU = YD + "uzakdogu-asya-turlari"
JAPAN = UZAKDOGU + "/japonya-turlari"
ITALY = YD + "avrupa/italya-turlari"
GREECE = YD + "balkanlar/yunanistan-turlari"
WA = "https://wa.me/905306796687"
SHOW_REVIEWS = False   # müşteri yorumları gerçek/doğrulanmış değilse kapalı kalır
SHOW_BLOG = False      # onurtour sitesinde yayınlanmış blog yazısı yokken kapalı kalır


def wa(t): return WA + "?text=" + urllib.parse.quote(t)
def cat(dest=None, q=None):
    if dest: return CAT + "#dest=" + urllib.parse.quote(dest)
    if q: return CAT + "#q=" + urllib.parse.quote(q)
    return CAT


s = SRC.read_text(encoding="utf8")
raw_b64 = re.findall(r'data:image/([a-z+]+);base64,([A-Za-z0-9+/=]+)', s)


def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c < n:
        sys.exit(f"BULUNAMADI ({c}/{n}): {a[:70]}")
    s = s.replace(a, b)


s = s.replace('905366236687', '905306796687')   # güncel WhatsApp (kullanıcı 21.11.2026)

# 1) WhatsApp mesajları: düzgün kodlama
rep("Merhaba%2C%20Onur%20Tour%20hakkında%20bilgi%20almak%20istiyorum.", urllib.parse.quote("Merhaba, Onur Tour hakkında bilgi almak istiyorum."), 5)
rep("Hac%20ve%20Umre%20hakkında%20bilgi%20almak%20istiyorum.", urllib.parse.quote("Hac ve Umre hakkında bilgi almak istiyorum."))

s = s.replace('0 536 623 66 87', '0 530 679 66 87')

# 2) Marka metni (Prex'ten kalan "PRΞX ELITE" rozeti ve bozuk ifadeler)
rep('<span aria-label="ONUR" class="prex-word">PR<span aria-hidden="true" class="prex-e"></span>X</span> ELITE', "ONUR ELITE")
rep("OnurTour İştiraki", "Onur Travel Group", 2)
rep("Onur Tour ve OnurTour güvencesiyle", "Onur Tour güvencesiyle")
rep("49+ Yıllık OnurTour Güvencesi", "49+ Yıllık Onur Tour Güvencesi")
rep("OnurTour'un yarım asrı aşkın deneyimi ve güvenilirliği Onur'in temelini oluşturur.",
    "Onur Tour'un 1977'den gelen deneyimi ve güvenilirliği, hizmet anlayışımızın temelini oluşturur.")
rep("© 2025 Onur Travel Group", '© <span id="yr">2026</span> Onur Travel Group')
rep("</body>", "<script>document.getElementById('yr').textContent=new Date().getFullYear();</script>\n</body>")

# 3) Kampanya kartları: sabit fiyat kaldırıldı
camp = iter([
    ("Güncel fiyat ve tarihler <small>cruise turlarında</small>", "Cruise Turlarını Gör →", cat(q="cruise")),
    ("Güncel fiyat ve tarihler <small>Japonya turlarında</small>", "Japonya Turlarını Gör →", JAPAN),
    ("Güncel fiyat için <small>WhatsApp'tan sorun</small>", "WhatsApp ile Sor →", wa("Kıbrıs Paketi hakkında güncel fiyat ve tarih bilgisi almak istiyorum.")),
])
def camp_sub(m):
    kf, label, href = next(camp)
    return f'<div class="kf">{kf}</div>\n<a class="kc" href="{href}" target="_blank" rel="noopener">{label}</a>'
s, n = re.subn(r'<div class="kf">€ [^<]*<small>/ kişi başı</small></div>\s*<a class="kc" href="[^"]*"[^>]*>WhatsApp ile Sor →</a>', camp_sub, s)
assert n == 3, f"kampanya kartı {n}/3"

# 4) Sezon kartları -> ilgili kategori / katalog
tak = iter([GREECE, ITALY, JAPAN, cat(q="cruise")])
s, n = re.subn(r'<a class="tak-cta" href="[^"]*" target="_blank">Bilgi Al →</a>',
               lambda m: f'<a class="tak-cta" href="{next(tak)}" target="_blank" rel="noopener">Güncel Turları Gör →</a>', s)
assert n == 4, f"sezon kartı {n}/4"

# 5) Destinasyon kartları tıklanabilir
bk = iter([("Kıbrıs Turları", wa("Kıbrıs turları hakkında bilgi almak istiyorum.")),   # sitede Kıbrıs kategorisi yok
           ("Avrupa Turları", AVRUPA), ("Uzak Doğu Turları", UZAKDOGU),
           ("Orta Doğu Turları", cat("Afrika & Orta Doğu")), ("Tüm Destinasyonlar", cat())])
def bk_sub(m):
    name, href = next(bk)
    return m.group(0) + f'<a class="bk-link" href="{href}" target="_blank" rel="noopener" aria-label="{name}"></a>'
s, n = re.subn(r'<div class="bk[^"]*">', bk_sub, s)
assert n == 5, f"bölge kartı {n}/5"

# 6) Tur tipi kartları (Premium/ECO/Balayı/Elite): ECO ve Balayı için sitede kategori yok -> WhatsApp
svc = iter([cat(), wa("ECO turlar hakkında bilgi almak istiyorum."), wa("Balayı ve özel dönem turları hakkında bilgi almak istiyorum."), "#elite"])
def svc_sub(m):
    href = next(svc); ext = "" if href.startswith("#") else ' target="_blank" rel="noopener"'
    return m.group(0) + f'<a class="card-link" href="{href}"{ext} aria-label="Turları gör"></a>'
s, n = re.subn(r'<div class="tk rev d\d">', svc_sub, s)
assert n == 4, f"tur tipi kartı {n}/4"

# 7) Cruise rotaları -> katalogda cruise araması; tadım kartları -> katalog filtreleri
s = s.replace('<li><div class="cd"></div>', f'<li><a class="li-link" href="{cat(q="cruise")}" target="_blank" rel="noopener" aria-label="Cruise turları"></a><div class="cd"></div>')
tad = iter([cat("İtalya"), cat("Japonya & Kore"), cat("Afrika & Orta Doğu"), cat("Benelüx")])
s, n = re.subn(r'<div class="tadk rev d\d">', lambda m: m.group(0) + f'<a class="card-link" href="{next(tad)}" target="_blank" rel="noopener" aria-label="Turları gör"></a>', s)
assert n == 4, f"tadım kartı {n}/4"

# 8) Hero çipleri: Premium/Exclusive -> katalog, Cruise -> cruise araması, Balayı/ECO -> WhatsApp, Elite -> bölüm
def chip(m):
    cls, lang, txt = m.group(1), m.group(2) or "", m.group(3)
    t = re.sub(r"<[^>]+>", "", txt).strip().upper()
    href = {"PREMIUM": cat(), "EXCLUSIVE": cat(), "CRUISE": cat(q="cruise"),
            "BALAYI": wa("Balayı turları hakkında bilgi almak istiyorum."), "ECO TURLAR": wa("ECO turlar hakkında bilgi almak istiyorum."),
            "ONUR ELITE": "#elite"}.get(t)
    if not href: return m.group(0)
    ext = "" if href.startswith("#") else ' target="_blank" rel="noopener"'
    return f'<a class="{cls}"{lang} href="{href}"{ext}>{txt}</a>'
s = re.sub(r'<div class="(badge(?: enfix)?)"( lang="en")?>(.*?)</div>', chip, s, flags=re.S)

# 9) Sahte / doğrulanamayan bölümler
if not SHOW_REVIEWS:
    a, b = s.index("<!-- YORUMLAR -->"), s.index("<!-- BLOG -->")
    s = s[:a] + s[b:]
    rep('<li><a href="#yorumlar">Yorumlar</a></li>', "")
if not SHOW_BLOG:
    a, b = s.index("<!-- BLOG -->"), s.index("<!-- REFERANSLAR -->")
    s = s[:a] + s[b:]

# 9a) Prex'ten kalan kullanılmayan CSS sınıfları
s = re.sub(r'\.prex-(?:word|e)[^{}]*\{[^}]*\}', '', s)

# 9b) Referanslar: Onur referansları Prex ile aynı -> 16 logoluk ızgara (ref/rNN.webp + list.txt "url|alt")
REFD = HERE / "ref"
REFS = sorted(REFD.glob("r*.webp"))
ALTS = [l.split("|")[1] for l in (REFD / "list.txt").read_text(encoding="utf8").splitlines()]
grid = '<div class="reflogos rev">' + "".join(f'<img loading="lazy" decoding="async" alt="{ALTS[i]}" src="ref/{f.name}">' for i, f in enumerate(REFS)) + "</div>"
s, nref = re.subn(r'<img alt="[^"]*" class="ref-img rev" src="data:[^"]*"[^>]*>', grid, s)
assert nref == 1, "referans görseli bulunamadı"

# 10) Katalog bağlantıları: menü, Hakkımızda, program CTA'sı, iletişim
rep('<li><a href="#turlar">Turlar</a></li>', f'<li><a href="#turlar">Turlar</a></li>\n<li><a href="{CAT}" target="_blank" rel="noopener">Katalog</a></li>')
rep('<div class="obx rev d2">', f'<div class="obx rev d2">', 1)
s = re.sub(r'(<div class="obp"><strong>onurgezi\.com</strong>[^<]*</div>\s*</div>)',
           r'\1\n<a class="btn-ab" href="' + CAT + r'" target="_blank" rel="noopener">Online Tur Kataloğunu Gör →</a>', s, count=1)
rep('<a class="btn-s" href="https://onurtour.com" target="_blank">onurtour.com</a>',
    f'<a class="btn-k" href="{CAT}" target="_blank" rel="noopener">Online Tur Kataloğu</a>\n<a class="btn-s" href="https://onurtour.com" target="_blank" rel="noopener">onurtour.com</a>')
s, n = re.subn(r"(</svg>\xa0Tüm Programlar için WhatsApp'tan Yazın</a>)", r'\1\n<a class="btn-kat" href="' + CAT + r'" target="_blank" rel="noopener">Güncel Tüm Turlar · Online Katalog →</a>', s, count=1)
assert n == 1

# 11) <head>
head_add = f'''<script>document.documentElement.classList.add('js')</script>
<meta name="theme-color" content="#111827">
<link rel="canonical" href="{CAT}brosur/">
<link rel="icon" type="image/png" sizes="32x32" href="{CAT}favicon-32.png">
<link rel="apple-touch-icon" href="{CAT}apple-touch-icon.png">
<meta property="og:type" content="website"><meta property="og:locale" content="tr_TR"><meta property="og:url" content="{CAT}brosur/">
<meta property="og:title" content="Onur Tour · Dijital Broşür">
<meta property="og:description" content="Onur Tour ve Onur Travel Group: yurt içi ve yurt dışı turlar, cruise, kültür turları, balayı ve kurumsal seyahat. 1977'den bu yana.">
<meta property="og:image" content="{CAT}og.jpg"><meta name="twitter:card" content="summary_large_image">
<style id="v2">{(HERE / "v2.css").read_text(encoding="utf8")}</style>
'''
rep("</head>", head_add + "</head>")

# 12) İngilizce sözcükler lang=en (büyük harfte İ yerine I)
EN = re.compile(r"\b(Cruise|CRUISE|Premium|PREMIUM|Exclusive|EXCLUSIVE|Elite|ELITE|Concierge|Business|First Class|VIP|MICE)\b")
parts = re.split(r"(<[^>]+>)", s); out = []; skip = 0
for p in parts:
    if p.startswith("<"):
        tl = p.lower()
        if tl.startswith(("<script", "<style", "<title")): skip += 1
        elif tl.startswith(("</script", "</style", "</title")): skip = max(0, skip - 1)
        out.append(p)
    elif skip or not p.strip():
        out.append(p)
    else:
        out.append(EN.sub(r'<span lang="en">\1</span>', p))
s = "".join(out)

# 13) Görseller: tekil dosya (aynı içerik tek kez), raster -> WebP, SVG olduğu gibi
WEBP.mkdir(exist_ok=True)
uniq, order = {}, []
def blob(ext, b64):
    return ext, base64.b64decode(b64)
h2name = {}
for i, (ext, b64) in enumerate(raw_b64):
    h = hashlib.md5(b64.encode()).hexdigest()
    if h in h2name: continue
    e = "svg" if ext.startswith("svg") else "webp"
    name = f"{len(h2name):02d}.{e}"; h2name[h] = name
    dst = WEBP / name
    if not dst.exists():
        data = base64.b64decode(b64)
        if e == "svg":
            dst.write_bytes(data)
        else:
            tmp = WEBP / f"_{len(h2name):02d}.{ext}"; tmp.write_bytes(data)
            subprocess.run(["cwebp", "-quiet", "-q", "80", "-resize", "1500", "0", str(tmp), "-o", str(dst)], check=True)
            # küçük resimlerde (logo/ikon) büyütme yapma
            tmp.unlink()
def to_name(m): return "img/" + h2name[hashlib.md5(m.group(2).encode()).hexdigest()]
pub = re.sub(r'data:image/([a-z+]+);base64,([A-Za-z0-9+/=]+)', to_name, s)
names = sorted({n for n in set(h2name.values()) if f'img/{n}' in pub})
first_img = names[0]
def lazy(m):
    if m.group(2) in ("00.svg", "01.svg", "02.svg") or m.group(2).endswith(".svg"): return m.group(0)
    return f'<img {m.group(1)}loading="lazy" decoding="async" src="img/{m.group(2)}"'
pub = re.sub(r'<img ([^>]*?)src="img/([\w.]+)"', lazy, pub)
IMG = PUBLIC.parent / "img"
if IMG.exists(): shutil.rmtree(IMG)
IMG.mkdir(parents=True)
for nme in names: shutil.copy(WEBP / nme, IMG / nme)
PUBLIC.parent.mkdir(parents=True, exist_ok=True)
RD = PUBLIC.parent / "ref"
if RD.exists(): shutil.rmtree(RD)
RD.mkdir()
for f in REFS: shutil.copy(f, RD / f.name)
PUBLIC.write_text(pub, encoding="utf8")

# tek dosyalık çevrimdışı sürüm (WhatsApp/e-posta ile göndermek için)
def inline(m):
    nme = h2name[hashlib.md5(m.group(2).encode()).hexdigest()]
    mime = "image/svg+xml" if nme.endswith(".svg") else "image/webp"
    return f"data:{mime};base64," + base64.b64encode((WEBP / nme).read_bytes()).decode()
single = re.sub(r'data:image/([a-z+]+);base64,([A-Za-z0-9+/=]+)', inline, s)
single = re.sub(r'src="ref/(r\d+\.webp)"', lambda m: 'src="data:image/webp;base64,' + base64.b64encode((REFD / m.group(1)).read_bytes()).decode() + '"', single)
OUT.write_text(single, encoding="utf8")
print("görsel:", len(names), "dosya,", sum((IMG / n).stat().st_size for n in names) // 1024, "KB | index.html:", PUBLIC.stat().st_size // 1024, "KB | tek dosya:", round(OUT.stat().st_size / 1024), "KB")
