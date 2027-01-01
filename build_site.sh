#!/bin/sh
# Cloudflare Pages derleme komutu: site dosyalarını public/ altına toplar (çıktı klasörü: public)
set -e
mkdir -p public/data public/hakkimizda
cp index.html style.css app.js _headers public/
cp hakkimizda.html public/hakkimizda/index.html
cp data/tours.json data/agents.json public/data/
python3 turradar.py public/turradar.json
