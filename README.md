# Musée des réussites de l’Humanité

Le musée couvre 2006–2046. Un hall avec un escalier monumental ouvre sur trois salles : **Passé** (2006–2015) à gauche, **Présent** (2016–2025) en face et **Futur** (œuvres imaginées pour 2030–2046) à droite. Chaque salle est un parcours en labyrinthe : des cimaises en zigzag imposent un sens de visite, et les tableaux sont accrochés dans l’ordre chronologique du parcours. Une mini-carte montre la position du visiteur et une barre de progression indique les œuvres vues dans chaque salle.

## Mise en ligne

Le site est publié sur **Cloudflare Pages**, relié à ce dépôt : chaque push sur `main` redéploie le site.
Réglages du projet Cloudflare Pages :

- Framework : *None*
- Commande de build : `mkdir -p public && cp index.html visite.html catalogue.html museum-layout.json public/ && cp -r src assets public/`
- Répertoire de sortie : `public`

Le site n'est pas déployé sur l'hébergement Infomaniak, pour ne pas toucher au site existant.

## Lancer la visite

Ouvrir PowerShell dans le dossier `musee-3d` et lancer un serveur HTTP local.

```powershell
python -m http.server 8765 --bind 127.0.0.1
```

Ouvrir [la visite 3D](http://127.0.0.1:8765/visite.html) ou [le catalogue](http://127.0.0.1:8765/catalogue.html). La page d’accueil est [index.html](http://127.0.0.1:8765/). Le dossier complet peut aussi être servi tel quel par un hébergeur statique. La 3D utilise WebGL 2. Le catalogue et les cartels HTML sont accessibles sans WebGL.

- **Clavier**. Tabuler jusqu’à la vue 3D. Avancer ou reculer avec Z/S, W/S ou ↑/↓. Utiliser Q/D ou A/D pour les pas latéraux, ←/→ pour tourner et E pour lire le cartel visé.
- **Souris**. Faire glisser la vue pour regarder puis cliquer sur une œuvre à proximité.
- **Tactile**. Maintenir une flèche pour marcher, faire glisser la vue pour regarder et toucher une œuvre pour lire son cartel.
- **Plan des salles**. Ouvrir la vue d’ensemble, choisir une salle, repérer ses œuvres sur le plan détaillé et entrer dans la salle.

## Modifier le musée

| Fichier | Responsabilité |
| --- | --- |
| `tools/build_layout.py` | Construit les trois salles en labyrinthe à partir des œuvres historiques (`tools/salles-origine.json`) et des œuvres du futur (`tools/oeuvres-futur.json`). Relancer `python3 tools/build_layout.py` après une modification. |
| `src/hud.js` | Mini-carte vue de dessus et barre de progression du parcours. |
| `museum-layout.json` | Architecture, coordonnées, couleurs, ambiances, mobilier et cartels. Les coordonnées sont en mètres. L’origine locale de chaque salle est son coin nord-ouest. |
| `src/gallery.js` | Chargement des données, zones et points d’entrée. |
| `src/scene.js` | Géométrie, chargement des salles proches, collisions, recherche des œuvres visées. |
| `src/sculptures.js` | Maquettes et sculptures low-poly. |
| `src/renderer.js` | Rendu WebGL 2, atlas de cartels, transparence, textures et éclairage. |
| `src/main.js`, `src/plan.js` | Navigation 3D, interactions, plans et cartels. |
| `src/catalog.js` | Catalogue HTML organisé par salle et par année. |

Les dimensions d’une œuvre décrivent son espace d’exposition. Son emprise dans le plan est centrée sur `position`. `allocationM2` décrit la surface indicative de scénographie autour de cet emplacement. Une rotation de ±π/2 échange les axes de l’emprise vue du dessus.

La géométrie des salles se construit à l’approche et les données de rendu sont libérées à l’éloignement. Les archives de la salle spatiale se chargent localement à l’approche de la salle. Le rendu se déclenche au déplacement, à l’interaction, au chargement d’une image ou au redimensionnement.

## Crédits visuels

| Fichier | Crédit | Droits et modification |
| --- | --- | --- |
| `assets/pluton.webp` | NASA / Johns Hopkins University Applied Physics Laboratory / Southwest Research Institute | Domaine public selon l’USGS. Réduction et compression WebP. [NASA](https://science.nasa.gov/photojournal/the-rich-color-variations-of-pluto/) · [Droits USGS](https://www.usgs.gov/media/images/pluto-new-horizons-mvic-enhanced-color-image) |
| `assets/m87.webp` | EHT Collaboration, via ESO | CC BY 4.0. Réduction et compression WebP. [Image ESO](https://www.eso.org/public/images/eso1907a/) · [Licence](https://creativecommons.org/licenses/by/4.0/) |
| `assets/marbre.webp` | Texture reprise du prototype | Crédit et licence non renseignés dans le prototype. |
| Maquettes et illustrations procédurales | Les Bronzés font du code | Représentations créées pour le musée. |

Les sources historiques ajoutées aux notices sont enregistrées dans le champ `source`. La sélection et les notices qui n’ont pas encore de lien restent à relire avant publication.

