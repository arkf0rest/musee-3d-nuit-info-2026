#!/bin/sh
# Commande de build Cloudflare Pages : copie les fichiers publics dans public/.
# Refuse de publier tant que les mentions légales contiennent « À COMPLÉTER ».
set -e
if grep -n "À COMPLÉTER" ./*.html; then
  echo "Compléter les mentions légales et la politique de confidentialité avant la mise en ligne." >&2
  exit 1
fi
rm -rf public
mkdir -p public
cp index.html visite.html catalogue.html mentions-legales.html confidentialite.html museum-layout.json _headers public/
cp -r src assets public/
echo "Site prêt dans public/ ($(find public -type f | wc -l) fichiers)."
