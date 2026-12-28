#!/usr/bin/env python3
"""onurtour sitemap -> data/raw.json (her kalkış = bir kayıt). Gece cron ile çalıştırılır."""
import gzip, json, re, sys, html, time, urllib.request
from datetime import date
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://www.onurtour.com"
OUT = Path(__file__).parent / "data" / "raw.json"
SKIP = Path(__file__).parent / "data" / "skip.json"
UA = {"User-Agent": "Mozilla/5.0 (OnurKatalogSync)", "Accept-Encoding": "gzip"}


def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                b = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    b = gzip.decompress(b)
                return b.decode("utf8", "replace")
        except Exception:
            time.sleep(1.5 * (i + 1))
    return None


def parse_dates(h):
    m = re.search(r"dates:\s*(\[\{.*?\}\]),\s*//", h, re.S)
    if not m:
        return []
    try:
        return [{"start": d["start_date"], "end": d.get("trip_end_date") or d["end_date"], "code": d.get("date_code")}
                for d in json.loads(m.group(1))]
    except Exception:
        return []


def parse_fuar(url, h):
    """"Fuar paketi" şablonu: Product JSON-LD yok; fiyat/tarih sayfa betiğinde. "Benzer fuarlar" kartlarındaki data-price başka turlarındır, okunmaz."""
    t = re.search(r"<h1>(.*?)</h1>", h, re.S)
    og = re.search(r'<meta property="og:title" content="([^"]*)', h)
    title = html.unescape(og.group(1)).replace(" | Onur Tour", "") if og else (html.unescape(t.group(1).strip()) if t else "")
    pm = re.search(r"baseAdult:\s*parseFloat\('([\d.]+)'\)", h)
    seed = re.search(r'data-bf-seed-unit="([\d.]+)"', h)
    price = (float(pm.group(1)) if pm else 0.0) or (float(seed.group(1)) if seed else 0.0)
    sm_ = re.search(r"currency:\s*'([^']*)'", h)
    cur = {"€": "EUR", "$": "USD", "£": "GBP", "₺": "TRY"}.get(sm_.group(1) if sm_ else "", "EUR")
    lead = re.search(r'<p class="ofd-lead">(.*?)</p>', h, re.S)
    meta = re.search(r'class="ofd-meta">(.*?)</div>', h, re.S)
    spans = [html.unescape(x.strip()) for x in re.findall(r"<span>(.*?)</span>", meta.group(1), re.S)] if meta else []
    dur = next((re.search(r"(\d+) gece / (\d+) gün", x) for x in spans if "gece" in x), None)
    img = re.search(r"--ofd-hero-image:url\('([^']+)'\)", h)
    return {
        "slug": url.rsplit("/", 1)[-1], "title": title,
        "desc": html.unescape(lead.group(1).strip()) if lead else "",
        "image": html.unescape(img.group(1)) if img else "",
        "destination": spans[0] if spans else "",
        "price": round(price, 2), "cur": cur, "base": price,
        "dates": parse_dates(h),
        "duration": f"{dur.group(2)} Gün / {dur.group(1)} Gece" if dur else "",
        "departure": "", "option": "", "code": "", "places": [], "metaTitle": title, "fuar": True,
    }


def parse(url):
    h = get(url)
    if not h:
        return None            # indirme hatası
    ld = None
    for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try:
            j = json.loads(m)
        except Exception:
            continue
        if j.get("@type") == "Product":
            ld = j
    if not ld:
        if "onur-fuar-detail" in h:
            return parse_fuar(url, h)
        return False           # tur sayfası değil
    pm = re.search(r"baseAdult:\s*parseFloat\('([\d.]+)'\)", h)
    dates = parse_dates(h)
    facts = {k.strip(): html.unescape(v.strip()) for k, v in re.findall(
        r'class="td-fact-label">([^<]+)</span>\s*<span class="td-fact-value">([^<]+)', h)}
    og = re.search(r'<meta property="og:title" content="([^"]*)', h)
    places = [html.unescape(p.strip()) for p in re.findall(r'class="td-place-chip"[^>]*>(?:\s*<[^>]+>)*\s*([^<]+)', h)]
    # Sitedeki liste kartı ve JSON-LD aynı değeri kullanır (offers.price + priceCurrency); katalog da BUNU gösterir.
    # baseAdult sayfanın taban fiyatıdır, kartla aynı olmayabilir (tarih/kampanya) ve para birimi sembolle gelir.
    off = ld.get("offers") or {}
    if isinstance(off, list): off = off[0] if off else {}
    base = float(pm.group(1)) if pm else 0.0
    try: price = float(off.get("price") or 0)
    except Exception: price = 0.0
    cur = (off.get("priceCurrency") or "").upper()
    if not cur:
        sm_ = re.search(r"currency:\s*'([^']*)'", h); cur = {"€": "EUR", "$": "USD", "£": "GBP", "₺": "TRY"}.get(sm_.group(1) if sm_ else "", "EUR")
    if price <= 0: price = base
    return {
        "slug": url.rsplit("/", 1)[-1],
        "title": ld["name"],
        "desc": ld.get("description", ""),
        "image": ld.get("image", ""),
        "destination": (ld.get("location") or {}).get("name", "") or facts.get("Varış (tur yeri)", ""),
        "price": round(price, 2), "cur": cur, "base": base,
        "dates": dates,
        "duration": facts.get("Süre", ""),
        "departure": facts.get("Kalkış noktası", ""),
        "option": facts.get("Seçenek", ""),
        "code": facts.get("Tur Kodu", ""),
        "places": places,
        "metaTitle": html.unescape(og.group(1)).replace(" | Onur Tour", "") if og else "",
    }


def fetch_rates(tours=()):
    """Liste kartlarından TL kuru çıkarır: {'EUR': x, 'USD': y} (1 birim kaç TL). Sıralama/filtre için; gösterilen fiyatı etkilemez."""
    import statistics
    r = {}
    for path in ("/", "/turlar"):
        h = get(BASE + path) or ""
        for p, tr, c in re.findall(r'data-price="([\d.]+)"\s+data-price-try="([\d.]+)"\s+data-price-currency="(\w+)"', h):
            if float(p) > 0: r.setdefault(c.upper(), []).append(float(tr) / float(p))
    rates = {c: round(statistics.median(v), 4) for c, v in r.items() if v}
    # listede görünmeyen para birimleri: TRY = 1; diğerleri o birimdeki bir turun sayfasındaki "≈ N ₺" ipucundan
    for c in {x.get("cur") for x in tours} - set(rates) - {None, ""}:
        if c == "TRY": rates["TRY"] = 1.0; continue
        for x in [y for y in tours if y.get("cur") == c][:5]:
            h = get(BASE + "/turlar/" + x["slug"]) or get(BASE + "/" + x["slug"]) or ""
            m = re.search(r'data-cta-start-price="([\d.]+)"', h); tl = re.search(r"≈\s*([\d.]+)\s*₺", h)
            if m and tl and float(m.group(1)) > 0:
                rates[c] = round(float(tl.group(1).replace(".", "")) / float(m.group(1)), 4); break
    return rates


def sitemap(waits=(30, 60, 120, 240, 300)):
    """Site haritasını al; site geçici olarak yanıt vermezse ~12 dk boyunca yeniden dene."""
    for w in (*waits, None):
        sm = get(BASE + "/sitemap.xml")
        if sm and "<loc>" in sm:
            return sm
        if w is None:
            sys.exit("HATA: site haritası alınamadı; önceki katalog verisi korunuyor.")
        print(f"site haritası alınamadı, {w} sn sonra yeniden denenecek", file=sys.stderr)
        time.sleep(w)


CAT_RE = re.compile(r"^/turlar/(.+)$")
CATS_OUT = Path(__file__).parent / "data" / "cats.json"


def list_slugs(h):
    """Kategori sayfasının JSON-LD ItemList'indeki tur slug'ları."""
    out = []
    for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try:
            j = json.loads(m)
        except Exception:
            continue
        for node in (j if isinstance(j, list) else [j]):
            if not isinstance(node, dict) or node.get("@type") == "BreadcrumbList":
                continue
            items = list(node.get("itemListElement") or [])
            for g in (node.get("@graph") or []):
                if isinstance(g, dict) and g.get("@type") != "BreadcrumbList":
                    items += g.get("itemListElement") or []
            for e in items:
                if not isinstance(e, dict):
                    continue
                u = e.get("url") or ((e.get("item") or {}).get("url") if isinstance(e.get("item"), dict) else None)
                if u:
                    out.append(u.rstrip("/").rsplit("/", 1)[-1])
    return out


def fetch_cats(sm):
    """{kategori_slug: [tur_slug, ...]}: sitedeki kategori sayfalarının tüm sayfaları (katalog kategori alanı ve site araçları için)."""
    paths = sorted({m.group(0) for u in re.findall(r"<loc>([^<]+)</loc>", sm) for m in [CAT_RE.match(u.replace(BASE, ""))] if m})

    def one(p):
        h = get(BASE + p)
        if h is None:
            return None
        last = max([int(n) for n in re.findall(r"[?&](?:amp;)?page=(\d+)", h)] or [1])
        seen = dict.fromkeys(list_slugs(h))
        for page in range(2, min(last, 200) + 1):
            h = get(BASE + p + f"?page={page}")
            if h is None:
                return None
            seen.update(dict.fromkeys(list_slugs(h)))
        return list(seen)

    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, paths))
    out = {}
    for p, r in zip(paths, res):
        if r:
            k = p.rsplit("/", 1)[-1]
            out[k] = list(dict.fromkeys(out.get(k, []) + r))
    bad = sum(1 for r in res if r is None)
    print(f"kategori: {len(out)} okundu, {bad} hata", file=sys.stderr)
    return out, bad


def main():
    """Varsayılan: tüm tur sayfaları her gün yenilenir (fiyatlar güncel kalsın); --inc ile artımlı."""
    full = "--inc" not in sys.argv   # fiyat değişince lastmod değişmeyebiliyor: varsayılan HER ZAMAN tam yenileme
    old, skip = {}, {}
    if OUT.exists():
        old = {t["slug"]: t for t in json.loads(OUT.read_text())["tours"]}
    if SKIP.exists():
        skip = json.loads(SKIP.read_text())          # tur olmayan sayfalar: {slug: lastmod}
    sm = sitemap()
    ents = [(u, lm) for u, lm in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]*)</lastmod>", sm) if u.rstrip("/") != BASE]
    slug_of = lambda u: u.rsplit("/", 1)[-1]
    # skip yalnız TUR OLMAYAN sayfalar içindir; bilinen bir tur geçici bir hatayla skip'e düşse bile her zaman yeniden denenir
    # (aksi halde eski fiyat sessizce kalıcı olurdu)
    todo = [u for u, lm in ents if (full or old.get(slug_of(u), {}).get("lastmod") != lm) and (skip.get(slug_of(u)) != lm or slug_of(u) in old)]
    print(f"{len(ents)} url, {len(todo)} yenilenecek ({'tam' if full else 'artımlı'})", file=sys.stderr)
    lm_of = dict(ents)
    with ThreadPoolExecutor(4) as ex:                    # 10 paralel istekte site tur yerine genel liste sayfası dönebiliyor
        res = list(ex.map(parse, todo))
    # indirme hatası (None) VEYA bilinen bir tur için "tur değil" (False = site yoğunken liste sayfası döndü): sırayla yeniden dene
    failed = [u for u, r in zip(todo, res) if r is None or (r is False and slug_of(u) in old)]
    res2 = {}
    for u in failed:
        for _ in range(3):
            r2 = parse(u)
            if r2: break
            time.sleep(1.5)
        res2[u] = r2
    res = [res2.get(u, r) if (u in res2 and res2[u]) else r for u, r in zip(todo, res)]
    res2 = {}
    fresh, new_skip = {}, dict(skip)
    gone = set()                                       # fuar sayfası fiyatsız ("Talep et"): katalogdan düşer
    for u, r in zip(todo, res):
        r = res2.get(u) if r is None else r
        if r and r.get("fuar"):
            o = old.get(slug_of(u), {})                # yeni şablonda olmayan alanlar eski kayıttan korunur
            for k in ("departure", "code", "places", "option", "image"):
                r[k] = r[k] or o.get(k, r[k])
            if o.get("destination") and r["destination"] == "Yurt Dışı Turlar":
                r["destination"] = o["destination"]
            if r["price"] <= 0:
                gone.add(slug_of(u))
        if r and r["price"] > 0:
            r["lastmod"] = lm_of[u]; fresh[slug_of(u)] = r
    new_skip.update({slug_of(u): lm_of[u] for u, r in zip(todo, res) if r is False and slug_of(u) not in old})
    for s in list(new_skip):
        if s in old: del new_skip[s]                  # eski sürümün hatalı skip kayıtlarını temizle
    tours = []
    for u, lm in ents:
        if slug_of(u) in gone:
            continue
        r = fresh.get(slug_of(u)) or old.get(slug_of(u))   # hata olursa eski kayıt korunur
        if r and r["price"] > 0:
            tours.append(r)
    stale = [slug_of(u) for u in todo if slug_of(u) in old and slug_of(u) not in fresh and slug_of(u) not in gone]
    print(f"yenilenemeyen (eski fiyatla kalan) tur: {len(stale)}", file=sys.stderr)
    if full and len(stale) > 0.03 * max(len(tours), 1):
        sys.exit(f"{len(stale)} tur yenilenemedi (eski fiyat kalacaktı); önceki veri korunuyor, workflow başarısız sayılsın.")
    if old and len(tours) < 0.7 * (len(old) - len(gone)):
        sys.exit("Çok az tur okundu, önceki veri korunuyor.")
    SKIP.write_text(json.dumps(new_skip))
    rates = fetch_rates(tours)
    if not rates and OUT.exists():
        rates = json.loads(OUT.read_text()).get("rates", {})   # kur alınamazsa eski kurlar korunur
    OUT.write_text(json.dumps({"generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "rates": rates, "tours": tours}, ensure_ascii=False))
    print(f"{len(tours)} tur yazıldı", file=sys.stderr)


def update_cats():
    """Kategori üyeliği (data/cats.json). Binlerce sayfa okur; 4 saatlik tur güncellemesinden AYRI, günde bir çalışır."""
    cats, bad = fetch_cats(sitemap())
    prev = json.loads(CATS_OUT.read_text()) if CATS_OUT.exists() else {}
    if cats and bad <= 0.1 * len(cats) and len(cats) >= 0.8 * len(prev):
        CATS_OUT.write_text(json.dumps(cats, ensure_ascii=False, separators=(",", ":")))
    else:
        sys.exit("kategori okuması eksik, önceki cats.json korunuyor")


if __name__ == "__main__":
    if "--cats" in sys.argv:
        update_cats()
    else:
        main()
