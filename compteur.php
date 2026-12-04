<?php
// Reçoit le nom de la page vue (envoyé par src/site.js) et l'ajoute au compteur de visites.
// Seuls l'horodatage et le nom de la page sont enregistrés : ni IP, ni navigateur, ni cookie.
declare(strict_types=1);
require __DIR__ . '/donnees/audience.inc.php';

header('Cache-Control: no-store');
header('X-Robots-Tag: noindex');

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    http_response_code(405);
    header('Allow: POST');
    exit;
}
// Refuse les envois venus d'un autre site (le navigateur indique l'origine de la requête).
$origine = $_SERVER['HTTP_SEC_FETCH_SITE'] ?? 'same-origin';
if ($origine !== 'same-origin') {
    http_response_code(403);
    exit;
}
$page = trim((string) file_get_contents('php://input', false, null, 0, 64));
if (!in_array($page, AUDIENCE_PAGES, true)) {
    http_response_code(400);
    exit;
}
// Les robots d'indexation ne sont pas comptés. L'en-tête est lu puis oublié, jamais enregistré.
$navigateur = $_SERVER['HTTP_USER_AGENT'] ?? '';
if ($navigateur === '' || preg_match('/bot|crawl|spider|slurp|preview/i', $navigateur)) {
    http_response_code(204);
    exit;
}
audience_enregistrer($page);
http_response_code(204);
