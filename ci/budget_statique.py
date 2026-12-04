#!/usr/bin/env python3
"""Budget de sobriété pour un site statique (HTML/CSS/JS/images) : échoue si un seuil est dépassé.

    python3 ci/budget_statique.py <dossier_du_site> [--image-ko 300] [--js-ko 150] [--css-ko 80] [--page-ko 1500]

Seuils par défaut : une image <= 300 Ko, tout le JS <= 150 Ko, tout le CSS <= 80 Ko,
poids total des fichiers d'une page + ses images <= 1 500 Ko. Ce sont des seuils de départ à ajuster
par l'équipe, pas une norme. Sans dépendance.
"""
import argparse
import os
import re
import sys

IMAGES = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif", ".svg")
IGNORES = {".git", "node_modules", ".github"}


def taille_ko(chemin):
    return os.path.getsize(chemin) / 1024


def main():
    p = argparse.ArgumentParser()
    p.add_argument("dossier")
    p.add_argument("--image-ko", type=float, default=300)
    p.add_argument("--js-ko", type=float, default=150)
    p.add_argument("--css-ko", type=float, default=80)
    p.add_argument("--page-ko", type=float, default=1500)
    a = p.parse_args()
    erreurs, js, css, fichiers = [], 0.0, 0.0, []
    for racine, dossiers, noms in os.walk(a.dossier):
        dossiers[:] = [d for d in dossiers if d not in IGNORES]
        for n in noms:
            c = os.path.join(racine, n)
            fichiers.append(c)
            k = taille_ko(c)
            if n.lower().endswith(IMAGES) and k > a.image_ko:
                erreurs.append(f"image trop lourde : {c} ({k:.0f} Ko > {a.image_ko:.0f} Ko)")
            if n.endswith(".js"):
                js += k
            if n.endswith(".css"):
                css += k
    if js > a.js_ko:
        erreurs.append(f"JavaScript total : {js:.0f} Ko > {a.js_ko:.0f} Ko")
    if css > a.css_ko:
        erreurs.append(f"CSS total : {css:.0f} Ko > {a.css_ko:.0f} Ko")
    for c in fichiers:
        if c.endswith(".html"):
            html = open(c, encoding="utf-8", errors="replace").read()
            poids = taille_ko(c)
            for ref in set(re.findall(r'(?:src|href)="([^"#?]+\.(?:jpe?g|png|gif|webp|avif|css|js))"', html)):
                f = os.path.normpath(os.path.join(os.path.dirname(c), ref))
                if os.path.isfile(f):
                    poids += taille_ko(f)
            if poids > a.page_ko:
                erreurs.append(f"page trop lourde : {c} ({poids:.0f} Ko > {a.page_ko:.0f} Ko)")
    print(f"Budget statique : {len(fichiers)} fichiers, JS {js:.0f} Ko, CSS {css:.0f} Ko, {len(erreurs)} dépassement(s)")
    for e in erreurs:
        print("  ✗", e)
    sys.exit(1 if erreurs else 0)


if __name__ == "__main__":
    main()
