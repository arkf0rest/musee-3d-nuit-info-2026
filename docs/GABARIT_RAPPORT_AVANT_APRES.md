# Musée : rapport avant / après (gabarit à remplir)

Principe : on mesure **avant** d'ajouter une fonctionnalité, puis **après**, avec la même commande.
Rien ici ne modifie le site ; l'outil ne fait que lire.

```bash
git pull
python3 ci/mesure_apres.py --json /tmp/avant.json        # 1. AVANT de coder
# ... ajouter la fonctionnalité ...
python3 ci/mesure_apres.py --comparer /tmp/avant.json    # 2. APRÈS : colle le tableau ci-dessous
python3 ci/budget_statique.py .                          # 3. budgets (images 300 Ko, JS 150 Ko, CSS 80 Ko, page 1 500 Ko)
python3 ci/greenscan.py --fail-on forte .                # 4. pistes de gaspillage
```

## Fonctionnalité : <nom>

- Commit avant : `<hash>` · commit après : `<hash>` · date : `<jj/mm>`
- Ce qui a changé, en une phrase : <…>

## Tableau (coller la sortie de `--comparer`)

| Mesure | Avant | Après | Variation |
|---|---|---|---|
| … | … | … | … |

## Lecture honnête (à remplir à la main)

- Ce qui a augmenté et **pourquoi c'est justifié** (ou pas) : <ex. texture plus nette = plus lourd>
- Ce qui reste sous les budgets : <oui/non, lesquels>
- Ce qui n'est **pas** mesuré ici : exécution du JS, rendu WebGL, énergie du GPU. Les temps de transfert sont
  **calculés** (poids gzip, 4G moyenne = 1,6 Mbit/s + 150 ms/requête ; fibre = 50 Mbit/s + 20 ms), pas chronométrés.
- Une optimisation envisagée mais non faite, et pourquoi : <…>

## Règle de langage

Ne jamais écrire « −X % » sans avoir lancé `--comparer` sur les deux états. Si le poids monte, on le dit.

## Exemple réel (mesuré le 4/12/2026)

Commit `d25c0d1` → `53121a3` (« Parquet de chêne et textures haute définition ») :

| Mesure | Avant | Après | Variation |
|---|---|---|---|
| Images (Ko) | 72,2 | 302,2 | +319 % |
| Plus grosse image (Ko) | 36,4 | 264,6 | +627 % |
| Total du site (Ko) | 232,6 | 463,2 | +99 % |
| `visite.html` gzip avec ses dépendances (Ko) | 105,7 | 335,7 | +218 % |
| `visite.html` transfert estimé 4G (s) | 2,34 | 3,52 | +50 % |

Lecture : le site a doublé de poids pour une meilleure qualité visuelle ; tout reste sous les budgets
(la plus grosse image, 265 Ko, est sous les 300 Ko). C'est un choix assumé, pas un gain : on ne l'annonce pas comme une économie.
