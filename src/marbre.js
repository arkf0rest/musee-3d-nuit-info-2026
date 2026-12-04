// Texture de marbre générée par le code (remplace une image dont l'auteur et la licence étaient inconnus).
// Bruit de valeur périodique + veines sinusoïdales : la texture se répète sans couture.
function bruitPeriodique(taille, graine) {
  const grille = new Float32Array(taille * taille);
  let etat = graine >>> 0;
  for (let i = 0; i < grille.length; i++) {
    etat = (etat * 1664525 + 1013904223) >>> 0;
    grille[i] = etat / 4294967296;
  }
  const lisse = t => t * t * (3 - 2 * t);
  return (x, y) => {
    const x0 = Math.floor(x), y0 = Math.floor(y);
    const fx = lisse(x - x0), fy = lisse(y - y0);
    const at = (i, j) => grille[((j % taille + taille) % taille) * taille + ((i % taille + taille) % taille)];
    const haut = at(x0, y0) + (at(x0 + 1, y0) - at(x0, y0)) * fx;
    const bas = at(x0, y0 + 1) + (at(x0 + 1, y0 + 1) - at(x0, y0 + 1)) * fx;
    return haut + (bas - haut) * fy;
  };
}

export function pixelsMarbre(cote = 512) {
  const octaves = [4, 8, 16, 32, 64].map((periode, i) => [periode, bruitPeriodique(periode, 7 + i * 101), 1 / 2 ** i]);
  const pixels = new Uint8ClampedArray(cote * cote * 4);
  for (let y = 0; y < cote; y++) {
    for (let x = 0; x < cote; x++) {
      const u = x / cote, v = y / cote;
      let turbulence = 0, fine = 0;
      for (const [periode, bruit, poids] of octaves) {
        turbulence += poids * bruit(u * periode, v * periode);
        fine += poids * bruit(u * periode + 31, v * periode + 17);
      }
      const d1 = Math.sin(Math.PI * (2 * u + 2 * v + 1.1 * turbulence));
      const d2 = Math.sin(Math.PI * (4 * u - 2 * v + 3.2 * fine));
      const veine = 0.62 * Math.exp(-d1 * d1 / 0.006) + 0.28 * Math.exp(-d2 * d2 / 0.0012);
      const valeur = 248 - 14 * turbulence - 190 * veine;
      const k = (y * cote + x) * 4;
      pixels[k] = pixels[k + 1] = pixels[k + 2] = valeur;
      pixels[k + 3] = 255;
    }
  }
  return pixels;
}

export function textureMarbre(cote = 512) {
  const toile = document.createElement('canvas');
  toile.width = toile.height = cote;
  toile.getContext('2d').putImageData(new ImageData(pixelsMarbre(cote), cote, cote), 0, 0);
  return toile;
}
