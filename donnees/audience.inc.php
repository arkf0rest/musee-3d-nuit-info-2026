<?php
// Compteur de visites du musée : code partagé par compteur.php (écriture) et stats.php (lecture).
// Une visite = une ligne (horodatage, page). Aucune adresse IP, aucun navigateur, aucun identifiant,
// aucun cookie. Les lignes de plus de 13 mois sont supprimées à chaque nouvelle visite.
declare(strict_types=1);

const AUDIENCE_PAGES = ['index', 'visite', 'catalogue', 'mentions-legales', 'confidentialite'];
const AUDIENCE_DUREE = '-13 months';

function audience_base(): PDO
{
    $base = new PDO('sqlite:' . __DIR__ . '/audience.sqlite', null, null, [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
    ]);
    $base->exec('PRAGMA busy_timeout = 3000');
    $base->exec('CREATE TABLE IF NOT EXISTS visites (
        id INTEGER PRIMARY KEY,
        horodatage INTEGER NOT NULL,
        page TEXT NOT NULL
    )');
    $base->exec('CREATE INDEX IF NOT EXISTS visites_horodatage ON visites (horodatage)');
    return $base;
}

function audience_enregistrer(string $page): void
{
    $base = audience_base();
    $base->prepare('INSERT INTO visites (horodatage, page) VALUES (?, ?)')->execute([time(), $page]);
    $base->prepare('DELETE FROM visites WHERE horodatage < ?')->execute([strtotime(AUDIENCE_DUREE)]);
}
