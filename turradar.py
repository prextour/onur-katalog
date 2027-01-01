#!/usr/bin/env python3
"""data/raw.json -> TurRadar veri beslemesi (https://turradar.com/besleme-belgesi). Kullanım: python3 turradar.py [çıktı]"""
import json, re, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "data" / "turradar.json"
today = date.today().isoformat()

tours = []
for t in json.loads((HERE / "data" / "raw.json").read_text())["tours"]:
    # kalkış başına fiyat elimizde yok: fiyat tur düzeyinde ("başlayan fiyat") verilir
    dates = sorted({(d["start"], d["end"] or d["start"]) for d in t["dates"] if d["start"] >= today})
    if not dates or t["price"] <= 0:
        continue
    r = {"kod": t["slug"], "ad": t["title"], "url": f"https://www.onurtour.com/{t['slug']}"}
    if t["image"]:
        r["gorsel"] = t["image"]
    m = re.search(r"(\d+)\s*Gün\s*/\s*(\d+)\s*Gece", t["duration"])
    if m:
        r["gun"], r["gece"] = int(m[1]), int(m[2])
    if t["places"]:
        r["guzergah"] = ", ".join(t["places"])
    if t["desc"]:
        r["aciklama"] = t["desc"]
    r["fiyat"], r["para_birimi"] = t["price"], t["cur"]
    r["kalkislar"] = [{"tarih": s, "donus": e} for s, e in dates]
    tours.append(r)

if not tours:
    sys.exit("HATA: tur yok, dosya yazılmadı")
out.write_text(json.dumps({"turlar": tours}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"{len(tours)} tur, {out.stat().st_size/1e6:.1f} MB -> {out}")
