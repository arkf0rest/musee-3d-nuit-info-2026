#!/usr/bin/env python3
"""Garde-fou « Conforme by design » : échoue si le site charge une ressource d'un autre domaine
(script, feuille de style, police, image, iframe, vidéo, requête réseau) ou dépose un cookie.

    python3 ci/verif_rgpd.py [dossier]

Les simples liens <a href="https://…"> restent permis : ils ne contactent le site tiers que si
l'utilisateur clique. Sans dépendance.
"""
import os
import re
import sys

IGNORES = {".git", ".github", ".wrangler", "node_modules", "public", "docs", "ci", "tools"}
EXTENSIONS = (".html", ".css", ".js", ".php")
REGLES = [
    (r'<(?:script|img|iframe|video|audio|source|embed|object|track)\b[^>]*\b(?:src|data|srcset)\s*=\s*["\']\s*(?:https?:)?//', "élément chargé depuis un autre site"),
    (r'<link\b[^>]*\bhref\s*=\s*["\']\s*(?:https?:)?//', "<link> vers un autre site (police, style, préchargement)"),
    (r'@import\s+(?:url\()?\s*["\']?\s*(?:https?:)?//', "@import depuis un autre site"),
    (r'url\(\s*["\']?\s*(?:https?:)?//', "url() CSS vers un autre site"),
    (r'\b(?:fetch|sendBeacon|EventSource|WebSocket)\s*\(\s*["\'`]\s*(?:https?:|wss?:)?//', "requête réseau vers un autre site"),
    (r'\bimport\s*(?:\(|[^;]*?\bfrom)\s*["\']\s*(?:https?:)?//', "module JavaScript importé d'un autre site"),
    (r'document\.cookie\s*=', "dépôt de cookie"),
    (r'\bsetcookie\s*\(|\bsession_start\s*\(', "dépôt de cookie côté serveur"),
    (r'fonts\.googleapis|fonts\.gstatic|googletagmanager|google-analytics|youtube\.com/embed|connect\.facebook\.net|platform\.twitter\.com', "service tiers connu pour pister"),
]


def main():
    dossier = sys.argv[1] if len(sys.argv) > 1 else "."
    problemes, vus = [], 0
    for racine, dossiers, noms in os.walk(dossier):
        dossiers[:] = [d for d in dossiers if d not in IGNORES]
        for nom in noms:
            if not nom.endswith(EXTENSIONS):
                continue
            chemin = os.path.join(racine, nom)
            vus += 1
            texte = open(chemin, encoding="utf-8", errors="replace").read()
            for motif, raison in REGLES:
                for m in re.finditer(motif, texte, re.IGNORECASE):
                    ligne = texte.count("\n", 0, m.start()) + 1
                    problemes.append(f"{chemin}:{ligne} : {raison}")
    print(f"Vérification RGPD : {vus} fichiers lus, {len(problemes)} problème(s)")
    for p in problemes:
        print("  ✗", p)
    return 1 if problemes else 0


if __name__ == "__main__":
    sys.exit(main())
