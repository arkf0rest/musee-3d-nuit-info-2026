<?php
// Statistiques de visite du musée, en lecture seule et publiques : les données sont anonymes
// (horodatage et page vue, rien d'autre). C'est la page que le jury consulte après sa visite témoin.
declare(strict_types=1);
require __DIR__ . '/donnees/audience.inc.php';

header('Cache-Control: no-store');
header('X-Robots-Tag: noindex');
date_default_timezone_set('Europe/Paris');

$noms = [
    'index' => 'Accueil',
    'visite' => 'Visite 3D',
    'catalogue' => 'Catalogue',
    'mentions-legales' => 'Mentions légales',
    'confidentialite' => 'Confidentialité',
];
$base = audience_base();
$total = (int) $base->query('SELECT COUNT(*) FROM visites')->fetchColumn();
$jour = $base->prepare('SELECT COUNT(*) FROM visites WHERE horodatage >= ?');
$jour->execute([time() - 86400]);
$dernier_jour = (int) $jour->fetchColumn();
$parPage = $base->prepare('SELECT page, COUNT(*) AS total, SUM(horodatage >= ?) AS recent FROM visites GROUP BY page ORDER BY total DESC');
$parPage->execute([time() - 30 * 86400]);
$parPage = $parPage->fetchAll();
$parJour = [];
foreach ($base->query('SELECT horodatage FROM visites WHERE horodatage >= ' . (time() - 14 * 86400)) as $ligne) {
    $cle = date('Y-m-d', (int) $ligne['horodatage']);
    $parJour[$cle] = ($parJour[$cle] ?? 0) + 1;
}
krsort($parJour);
$dernieres = $base->query('SELECT horodatage, page FROM visites ORDER BY id DESC LIMIT 30')->fetchAll();
$h = fn(string $texte): string => htmlspecialchars($texte, ENT_QUOTES, 'UTF-8');
?><!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="referrer" content="same-origin">
  <meta name="robots" content="noindex">
  <title>Statistiques de visite — Musée des réussites</title>
  <link rel="stylesheet" href="./src/style.css">
</head>
<body class="legal-page">
  <header class="masthead">
    <a class="wordmark" href="./catalogue.html">Musée des réussites</a>
    <nav class="navigation" aria-label="Navigation principale">
      <a href="./catalogue.html">Catalogue</a>
      <a href="./visite.html">Visite 3D</a>
    </nav>
  </header>
  <main class="legal">
    <h1>Statistiques de visite</h1>
    <p>Mesure d’audience du site, en accès public et en lecture seule. Chaque page vue ajoute une ligne qui contient seulement <strong>l’heure</strong> et <strong>le nom de la page</strong> : ni adresse IP, ni navigateur, ni identifiant, ni cookie. Détails dans la <a href="./confidentialite.html#audience">politique de confidentialité</a>.</p>
    <p class="stats-now">Page générée le <?= $h(date('d/m/Y à H:i:s')) ?> (heure de Paris). <a href="./stats.php">Actualiser</a></p>

    <section aria-labelledby="t-dernieres">
      <h2 id="t-dernieres">Dernières visites</h2>
      <p>Pour la visite témoin : ouvrez une page du site, puis actualisez cette page. Votre visite apparaît en tête de liste, à la seconde près.</p>
      <?php if (!$dernieres): ?>
        <p>Aucune visite enregistrée pour l’instant.</p>
      <?php else: ?>
      <table>
        <thead><tr><th scope="col">Date et heure (Paris)</th><th scope="col">Page vue</th></tr></thead>
        <tbody>
        <?php foreach ($dernieres as $v): ?>
          <tr><td><?= $h(date('d/m/Y H:i:s', (int) $v['horodatage'])) ?></td><td><?= $h($noms[$v['page']] ?? $v['page']) ?></td></tr>
        <?php endforeach; ?>
        </tbody>
      </table>
      <?php endif; ?>
    </section>

    <section aria-labelledby="t-total">
      <h2 id="t-total">Vue d’ensemble</h2>
      <p><strong><?= $total ?></strong> pages vues sur les 13 derniers mois, dont <strong><?= $dernier_jour ?></strong> ces dernières 24 heures.</p>
      <?php if ($parPage): ?>
      <table>
        <thead><tr><th scope="col">Page</th><th scope="col">30 derniers jours</th><th scope="col">13 derniers mois</th></tr></thead>
        <tbody>
        <?php foreach ($parPage as $p): ?>
          <tr><td><?= $h($noms[$p['page']] ?? $p['page']) ?></td><td><?= (int) $p['recent'] ?></td><td><?= (int) $p['total'] ?></td></tr>
        <?php endforeach; ?>
        </tbody>
      </table>
      <?php endif; ?>
      <?php if ($parJour): ?>
      <h3>Pages vues par jour (14 derniers jours)</h3>
      <table>
        <thead><tr><th scope="col">Jour</th><th scope="col">Pages vues</th></tr></thead>
        <tbody>
        <?php foreach ($parJour as $j => $n): ?>
          <tr><td><?= $h(date('d/m/Y', strtotime($j))) ?></td><td><?= $n ?></td></tr>
        <?php endforeach; ?>
        </tbody>
      </table>
      <?php endif; ?>
    </section>
    <p class="legal-note">Les visites des personnes qui se sont opposées à la mesure, ou dont le navigateur envoie le signal « Global Privacy Control », ne sont pas comptées. Les robots d’indexation non plus.</p>
  </main>
  <footer class="site-footer">
    <nav aria-label="Informations légales">
      <a href="./mentions-legales.html">Mentions légales</a>
      <a href="./confidentialite.html">Confidentialité</a>
      <a href="./stats.php" aria-current="page">Statistiques de visite</a>
    </nav>
  </footer>
</body>
</html>
