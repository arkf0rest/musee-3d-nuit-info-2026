# Rapport GreenSkill : état avant

Analyse en lecture seule du dépôt (commit `d25c0d1`, 15 fichiers, 280 Ko hors `.git`) avec le scanner
GreenSkill puis lecture des fichiers de chargement. Aucun code du musée n'est modifié par cette PR.

## Chiffres
| Mesure | Valeur |
|---|---|
| JavaScript total | 60 Ko (7 fichiers, 1 489 lignes) |
| CSS total | 9 Ko |
| Images | 3 WebP : 37 Ko, 34 Ko, 2 Ko |
| `museum-layout.json` | 84 Ko brut, 53 Ko minifié, 10,3 Ko gzip (9,6 Ko si minifié) |
| Pistes du scanner | 10, toutes 🟢 (0 🔴, 0 🟠) |
| Budget de poids (300 / 150 / 80 / 1 500 Ko) | 0 dépassement |

## Lecture
Le projet est déjà sobre, et c'est voulu : rendu déclenché seulement au déplacement ou à l'interaction
(pas de boucle d'animation continue), géométrie des salles construite à l'approche et libérée à l'éloignement,
images WebP légères, catalogue HTML en `loading="lazy"`, aucun framework ni dépendance.

Les 10 pistes 🟢 sont des boucles imbriquées bornées (3D low-poly, quelques éléments) : à ne pas corriger.

## Seule piste mesurée
`museum-layout.json` (84 Ko) est chargé en entier avec `await fetch` au démarrage du module (`src/gallery.js:1`),
y compris pour le catalogue. Le minifier gagnerait 31 Ko en brut mais **0,7 Ko en gzip** : sur un hébergeur qui
compresse (GitHub Pages, Netlify, Vercel), le gain est négligeable. Pas de correction proposée.

## Ce que cette PR ajoute
Seulement un garde-fou, pour que le musée reste sobre quand l'équipe y ajoutera des œuvres :
`.github/workflows/greenskill.yml`, `ci/greenscan.py` et `ci/budget_statique.py` (Python standard, sans dépendance).
La CI échoue si une piste 🔴 apparaît ou si une image dépasse 300 Ko, le JS 150 Ko, le CSS 80 Ko, une page 1 500 Ko.

## Limites
Analyse statique + lecture, sans mesure d'exécution dans un navigateur (pas de profil GPU ni de Lighthouse).
Les seuils du budget sont des points de départ, pas une norme.
