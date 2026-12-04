#!/usr/bin/env python3
"""Photographie de sobriété du site, rejouable en une commande, sans dépendance.

    python3 ci/mesure_apres.py                      # affiche le tableau
    python3 ci/mesure_apres.py --json avant.json    # enregistre l'état (à faire AVANT de coder)
    python3 ci/mesure_apres.py --comparer avant.json  # tableau avant / après avec variations

Mesuré : poids brut et gzip (JS, CSS, images, JSON), poids et nombre de requêtes par page,
pistes du scanner GreenSkill par gravité. Estimé (et dit tel quel) : temps de transfert sur deux
profils réseau, calculé à partir des poids gzip ; ce n'est PAS un temps de chargement mesuré
(il ne compte ni l'exécution du JS ni le rendu WebGL).
Ne modifie aucun fichier du site : seule l'option --json écrit le fichier demandé.
"""
import argparse
import gzip
import json
import os
import re
import subprocess
import sys

IGNORES = {".git", "node_modules", ".github", "ci", "docs"}
IMAGES = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif", ".svg")
# (nom, débit en Mbit/s, latence par requête en ms) : hypothèses simples, modifiables ici
PROFILS = [("4G moyenne", 1.6, 150), ("fibre", 50.0, 20)]
REF_HTML = re.compile(r'(?:src|href)="([^"#?:]+\.(?:css|js|mjs|webp|png|jpe?g|gif|avif|svg|json))"')
REF_JS = re.compile(r"""['"`]([\w./-]+\.(?:webp|png|jpe?g|gif|avif|svg|json|css|m?js))['"`]""")


def ko(octets):
    return octets / 1024


def gz(chemin):
    with open(chemin, "rb") as f:
        return len(gzip.compress(f.read(), 6))


def lister(racine):
    for dossier, noms, fichiers in os.walk(racine):
        noms[:] = [d for d in noms if d not in IGNORES]
        for n in fichiers:
            yield os.path.join(dossier, n)


def type_de(chemin):
    n = chemin.lower()
    if n.endswith((".js", ".mjs")):
        return "js"
    if n.endswith(".css"):
        return "css"
    if n.endswith(IMAGES):
        return "images"
    if n.endswith(".json"):
        return "json"
    if n.endswith(".html"):
        return "html"
    return "autres"


def dependances(page, racine):
    """Fichiers chargés par une page : directement (HTML) puis par le JS qu'elle charge."""
    vus, pile = set(), [page]
    while pile:
        c = pile.pop()
        if c in vus:
            continue
        vus.add(c)
        if not c.endswith((".html", ".js", ".mjs", ".json")):
            continue
        texte = open(c, encoding="utf-8", errors="replace").read()
        motif = REF_HTML if c.endswith(".html") else REF_JS  # le JSON (museum-layout.json) cite aussi des images
        for ref in motif.findall(texte):
            for base in (os.path.dirname(c), racine):
                f = os.path.normpath(os.path.join(base, ref.lstrip("/")))
                if os.path.isfile(f):
                    pile.append(f)
                    break
    return vus


def temps_s(octets, requetes, debit_mbit, latence_ms):
    return octets * 8 / (debit_mbit * 1e6) + requetes * latence_ms / 1000


def scanner(racine):
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "greenscan.py")
    cibles = [os.path.join(racine, d) for d in sorted(os.listdir(racine))
              if d not in IGNORES and not d.startswith(".")]
    r = subprocess.run([sys.executable, script, "--json", *cibles], capture_output=True, text=True)
    try:
        constats = json.loads(r.stdout)["constats"]
    except (ValueError, KeyError):
        return {"forte": None, "moyenne": None, "faible": None}
    return {g: sum(1 for c in constats if c["gravite"] == g) for g in ("forte", "moyenne", "faible")}


def mesurer(racine):
    fichiers = list(lister(racine))
    m = {}
    for t in ("js", "css", "images", "json", "html", "autres"):
        lot = [f for f in fichiers if type_de(f) == t]
        m[f"{t}_fichiers"] = len(lot)
        m[f"{t}_ko"] = round(ko(sum(os.path.getsize(f) for f in lot)), 1)
        m[f"{t}_gzip_ko"] = round(ko(sum(gz(f) for f in lot)), 1)
    m["total_ko"] = round(sum(m[f"{t}_ko"] for t in ("js", "css", "images", "json", "html", "autres")), 1)
    m["plus_grosse_image_ko"] = round(max([ko(os.path.getsize(f)) for f in fichiers if type_de(f) == "images"] or [0]), 1)
    pages = {}
    for p in sorted(f for f in fichiers if f.endswith(".html")):
        dep = dependances(p, racine)
        octets = sum(gz(f) for f in dep)
        pages[os.path.relpath(p, racine)] = {
            "requetes": len(dep),
            "brut_ko": round(ko(sum(os.path.getsize(f) for f in dep)), 1),
            "gzip_ko": round(ko(octets), 1),
            **{f"transfert_{n.replace(' ', '_')}_s": round(temps_s(octets, len(dep), d, l), 2) for n, d, l in PROFILS},
        }
    m["pages"] = pages
    m["pistes"] = scanner(racine)
    return m


def lignes(m):
    """Liste (libellé, valeur) à plat, pour l'affichage et la comparaison."""
    out = [(f"{t.upper()} brut (Ko) [{m[t + '_fichiers']} fichiers]", m[f"{t}_ko"]) for t in ("js", "css", "images", "json", "html")]
    out += [(f"{t.upper()} gzip (Ko)", m[f"{t}_gzip_ko"]) for t in ("js", "css", "images", "json")]
    out += [("Total brut (Ko)", m["total_ko"]), ("Plus grosse image (Ko)", m["plus_grosse_image_ko"])]
    for nom, p in m["pages"].items():
        out.append((f"{nom} : requêtes", p["requetes"]))
        out.append((f"{nom} : gzip (Ko)", p["gzip_ko"]))
        for n, _, _ in PROFILS:
            out.append((f"{nom} : transfert estimé {n} (s)", p[f"transfert_{n.replace(' ', '_')}_s"]))
    for g in ("forte", "moyenne", "faible"):
        out.append((f"Pistes scanner {g}", m["pistes"][g]))
    return out


def variation(a, b):
    if a is None or b is None:
        return "n/d"
    if a == b:
        return "0 %"
    return "nouveau" if a == 0 else f"{(b - a) / a * 100:+.0f} %"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dossier", nargs="?", default=".")
    p.add_argument("--json", metavar="FICHIER", help="enregistre la mesure (état « avant »)")
    p.add_argument("--comparer", metavar="FICHIER", help="compare à une mesure enregistrée")
    a = p.parse_args()
    m = mesurer(a.dossier)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False, indent=1)
        print(f"Mesure enregistrée dans {a.json}")
    if a.comparer:
        avant = dict(lignes(json.load(open(a.comparer, encoding="utf-8"))))
        print("| Mesure | Avant | Après | Variation |\n|---|---|---|---|")
        for lib, val in lignes(m):
            av = avant.get(lib)
            print(f"| {lib} | {'—' if av is None else av} | {val} | {variation(av, val)} |")
    else:
        print("| Mesure | Valeur |\n|---|---|")
        for lib, val in lignes(m):
            print(f"| {lib} | {val} |")
    print("\nLes temps de transfert sont calculés (poids gzip, débit et latence supposés), pas mesurés.")


if __name__ == "__main__":
    main()
