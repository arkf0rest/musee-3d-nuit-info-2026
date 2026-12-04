#!/usr/bin/env python3
"""GreenSkill - pré-détection heuristique de structures de code énergivores.

Usage :
    python3 greenscan.py <fichier|dossier> [...] [--json] [--min-gravite forte|moyenne|faible]

Sans dépendance externe (Python 3.8+). Les résultats sont des PISTES à vérifier
en lisant le code : le scanner ne comprend pas la sémantique, il repère des motifs
(appel réseau/BDD/I-O dans une boucle, concaténation en boucle, SELECT *, ...).
"""
import argparse
import json
import os
import re
import subprocess
import sys

EXTENSIONS = {
    ".py": "python",
    ".js": "js", ".jsx": "js", ".mjs": "js", ".cjs": "js",
    ".ts": "js", ".tsx": "js", ".vue": "js", ".svelte": "js",
    ".php": "php",
    ".cs": "csharp",
    ".java": "java", ".kt": "java",
    ".sql": "sql",
    ".html": "html", ".htm": "html", ".twig": "html", ".cshtml": "html",
    ".razor": "html", ".blade.php": "php",
}
IGNORED_DIRS = {
    "node_modules", ".git", "vendor", "dist", "build", "bin", "obj", "target",
    "__pycache__", ".venv", "venv", ".next", ".nuxt", "coverage", ".idea", ".vscode",
}
GRAVITE_ORDRE = {"forte": 0, "moyenne": 1, "faible": 2}
ICONES = {"forte": "🔴", "moyenne": "🟠", "faible": "🟢"}

# Début de boucle, par langage : mots-clés (for/while/foreach) et appels à callback (.map, .forEach...).
LOOP_START = {
    "python": re.compile(r"^\s*(async\s+)?(for|while)\b.*:\s*(#.*)?$"),
}
LOOP_KW = {
    "js": re.compile(r"(^|[^\w.])(for|while)\s*\("),
    "php": re.compile(r"(^|[^\w])(for|foreach|while)\s*\("),
    "csharp": re.compile(r"(^|[^\w])(for|foreach|while)\s*\("),
    "java": re.compile(r"(^|[^\w])(for|while)\s*\("),
}
LOOP_CALL = {
    "js": re.compile(r"\.(forEach|map|flatMap|filter|reduce|some|every)\s*\("),
    "php": re.compile(r"\barray_(map|filter|walk)\s*\(|->(each|map|filter)\s*\("),
    "csharp": re.compile(r"\.ForEach\s*\(|Parallel\.For(Each)?(Async)?\s*\(|\.Select\s*\(\s*\w+\s*=>"),
    "java": re.compile(r"\.forEach\s*\(|\.(map|filter)\s*\(\s*\w+\s*->"),
}

# (id, langages, regex, nécessite_boucle, gravité, catégorie, message, correction)
RULES = [
    # --- Réseau en boucle ---
    ("NET-LOOP", {"js"}, r"\b(fetch|axios(\.\w+)?|\$http\.\w+|http\.(get|post|put|delete)|got|ky)\s*\(",
     True, "forte", "Réseau", "Appel HTTP dans une boucle (n allers-retours)",
     "Endpoint batch / regrouper les ids ; sinon Promise.all borné"),
    ("NET-LOOP", {"python"}, r"\b(requests|httpx|session|client|urllib\.request)\.(get|post|put|delete|patch|request|urlopen)\s*\(",
     True, "forte", "Réseau", "Appel HTTP dans une boucle (n allers-retours)",
     "Endpoint batch ; sinon Session/AsyncClient + gather borné"),
    ("NET-LOOP", {"php"}, r"\b(file_get_contents\s*\(\s*['\"]https?|curl_exec\s*\(|Http::(get|post|put|delete)|->request\s*\()",
     True, "forte", "Réseau", "Appel HTTP dans une boucle (n allers-retours)",
     "Endpoint batch ; sinon Http::pool / curl_multi"),
    ("NET-LOOP", {"csharp"}, r"\.(GetAsync|PostAsync|PutAsync|DeleteAsync|SendAsync|GetStringAsync|GetFromJsonAsync)\s*\(",
     True, "forte", "Réseau", "Appel HTTP dans une boucle (n allers-retours)",
     "Endpoint batch ; sinon Task.WhenAll borné par SemaphoreSlim"),
    ("NET-LOOP", {"java"}, r"\.(getForObject|getForEntity|postForObject|exchange|send|sendAsync|retrieve)\s*\(",
     True, "forte", "Réseau", "Appel HTTP dans une boucle (n allers-retours)",
     "Endpoint batch ; sinon CompletableFuture borné"),
    ("NET-NEWCLIENT", {"csharp"}, r"new\s+HttpClient\s*\(",
     False, "moyenne", "Réseau", "new HttpClient() : nouvelle connexion/TLS à chaque instance",
     "IHttpClientFactory ou instance partagée"),

    # --- BDD en boucle ---
    ("DB-LOOP", {"js"}, r"\b(prisma\.\w+\.\w+|\w+Repository\.\w+|\.(findOne|findUnique|findFirst|findByPk|findById|query|execute|save|insert|update)\s*\()",
     True, "forte", "BDD", "Requête BDD dans une boucle (N+1 probable)",
     "findMany/where in, include, insertion en lot"),
    ("DB-LOOP", {"python"}, r"(\.objects\.\w+\(|\.(filter|save|delete|create|execute|first|scalar|bulk_create)\s*\(|session\.(add|query|execute)\s*\(|cursor\.execute\s*\()",
     True, "forte", "BDD", "Requête/écriture BDD dans une boucle (N+1 probable)",
     "select_related/prefetch_related, filter(id__in=...), bulk_create/bulk_update"),
    ("DB-LOOP", {"php"}, r"(->(query|prepare|execute|find|findOneBy|findBy|first|save|persist|flush|get)\s*\(|::(find|where|create|firstWhere)\s*\(|mysqli_query\s*\()",
     True, "forte", "BDD", "Requête/écriture BDD dans une boucle (N+1 probable)",
     "with()/withCount(), whereIn, insert en lot, JOIN FETCH"),
    ("DB-LOOP", {"csharp"}, r"(\.(Find|FindAsync|FirstOrDefault|FirstOrDefaultAsync|SingleOrDefault|SingleOrDefaultAsync|ExecuteReader|ExecuteNonQuery|ExecuteScalar|Query|QueryAsync)\s*\()",
     True, "forte", "BDD", "Requête/écriture BDD dans une boucle (N+1 probable)",
     "Include/projection, Where(ids.Contains), SaveChanges hors boucle"),
    ("DB-LOOP", {"java"}, r"((\.|\b)(findById|findBy\w+)\s*\(|\.(getOne|getReferenceById|save|executeQuery|executeUpdate|createQuery|query|queryForObject)\s*\()",
     True, "forte", "BDD", "Requête/écriture BDD dans une boucle (N+1 probable)",
     "findAllById, join fetch / @EntityGraph, saveAll + batch"),
    ("DB-SAVE-LOOP", {"csharp"}, r"\.SaveChanges(Async)?\s*\(",
     True, "forte", "BDD", "SaveChanges dans une boucle : une transaction par itération",
     "Un seul SaveChanges après la boucle"),

    # --- Concaténation de chaînes en boucle ---
    ("STR-CONCAT", {"csharp", "java"}, r"\b\w+\s*\+=\s*[^;]*(\"|\.ToString\(\)|\.toString\(\)|String\.|string\.)",
     True, "moyenne", "Mémoire", "Concaténation de chaîne en boucle (copie O(n²))",
     "StringBuilder / string.Join / Collectors.joining"),
    ("STR-CONCAT", {"python"}, r"\b\w+\s*\+=\s*(f?[\"']|str\(|\w+\s*\+\s*[\"'])",
     True, "faible", "Mémoire", "Concaténation de chaîne en boucle (sans effet dans une fonction locale ; O(n²) au niveau module ou sur un attribut)",
     "''.join(...) si la variable est globale / un attribut ; sinon mesurer avant de changer"),
    ("STR-CONCAT", {"php"}, r"\$\w+\s*\.=",
     True, "faible", "Mémoire", "Concaténation de chaîne en boucle",
     "Tableau + implode, ou écriture en flux si gros volume"),
    ("STR-CONCAT", {"js"}, r"\.innerHTML\s*\+=",
     True, "moyenne", "CPU", "innerHTML += en boucle : re-parsing et reflow à chaque tour",
     "Construire une fois (map().join('')) ou DocumentFragment"),

    # --- Recherche linéaire en boucle ---
    ("AWAIT-LOOP", {"js"}, r"\bawait\s+(?!Promise\.|null\b)", True, "faible", "Réseau",
     "await dans une boucle : appels exécutés l'un après l'autre (latence × n) ; à valider, le séquentiel est parfois voulu (ordre, limite de débit)",
     "Si les itérations sont indépendantes : un appel groupé (batch) ou Promise.all borné"),
    ("LIN-SEARCH", {"js"}, r"^(?!\s*function\s+_\w+\().*\.(includes|indexOf|find|findIndex)\s*\((?![\s]*[\"'`/])",
     True, "faible", "CPU", "Recherche linéaire dans une boucle (O(n·m))",
     "Construire un Set/Map hors de la boucle"),
    ("LIN-SEARCH", {"python"}, r"\bif\s+.+\s+(not\s+)?in\s+(self\.)?\w*(list|liste|ids|items|elements|values|tab)\w*\s*:",
     True, "moyenne", "CPU", "Test d'appartenance à une liste dans une boucle (O(n·m))",
     "Convertir en set() hors de la boucle"),
    ("LIN-SEARCH", {"python"}, r"\bif\s+[\w.\[\]'\"]+\s+(not\s+)?in\s+(self\.)?\w+\s*[:\])}]",
     True, "faible", "CPU", "Test d'appartenance dans une boucle : vérifier que la collection est un set ou un dict, pas une liste",
     "Convertir en set() hors de la boucle si c'est une liste"),
    ("LIN-SEARCH", {"php"}, r"\b(in_array|array_search)\s*\(",
     True, "moyenne", "CPU", "in_array/array_search dans une boucle (O(n·m))",
     "array_flip puis isset()"),
    ("LIN-SEARCH", {"csharp"}, r"\.(Contains|Any|FirstOrDefault|Where|IndexOf)\s*\(\s*\w+\s*=>",
     True, "moyenne", "CPU", "Recherche LINQ linéaire dans une boucle (O(n·m))",
     "HashSet / Dictionary / ToLookup construits une fois"),
    ("LIN-SEARCH", {"java"}, r"\.(contains|indexOf)\s*\(|\.stream\(\)\.filter\(",
     True, "moyenne", "CPU", "Recherche linéaire dans une boucle (O(n·m))",
     "HashSet / HashMap construits une fois"),

    # --- Recompilation / réallocation en boucle ---
    ("REGEX-LOOP", {"js"}, r"new\s+RegExp\s*\(", True, "moyenne", "CPU",
     "RegExp construite à chaque itération", "Sortir la RegExp de la boucle"),
    ("REGEX-LOOP", {"python"}, r"\bre\.compile\s*\(", True, "moyenne", "CPU",
     "re.compile dans une boucle", "Compiler au niveau module"),
    ("REGEX-LOOP", {"csharp"}, r"new\s+Regex\s*\(", True, "moyenne", "CPU",
     "Regex construite à chaque itération", "static readonly Regex / [GeneratedRegex]"),
    ("REGEX-LOOP", {"java"}, r"Pattern\.compile\s*\(|\.matches\s*\(\s*\"|\.replaceAll\s*\(|\.split\s*\(\s*\"[^\"]{2,}",
     True, "moyenne", "CPU", "Regex compilée à chaque itération", "static final Pattern"),
    ("ALLOC-LOOP", {"java"}, r"new\s+SimpleDateFormat\s*\(", False, "faible", "Mémoire",
     "SimpleDateFormat créé à chaque appel", "DateTimeFormatter statique"),
    ("CLONE-JSON", {"js"}, r"JSON\.parse\s*\(\s*JSON\.stringify", False, "moyenne", "CPU",
     "Clonage par JSON.parse(JSON.stringify(...))", "structuredClone ou copie ciblée"),

    # --- I/O disque ---
    ("IO-LOOP", {"python"}, r"\bopen\s*\(", True, "forte", "I/O", "Ouverture de fichier dans une boucle",
     "Ouvrir une fois avant la boucle"),
    ("IO-LOOP", {"js"}, r"\bfs\.(readFile|writeFile|appendFile|readFileSync|writeFileSync|appendFileSync)\s*\(",
     True, "forte", "I/O", "I/O fichier dans une boucle", "Lire/écrire une fois, ou flux (stream)"),
    ("IO-LOOP", {"php"}, r"\b(fopen|file_put_contents|file_get_contents\s*\(\s*\$)\s*\(?",
     True, "forte", "I/O", "I/O fichier dans une boucle", "Ouvrir une fois, écrire en flux"),
    ("IO-LOOP", {"csharp"}, r"File\.(AppendAllText|WriteAllText|ReadAllText|ReadAllLines|Open\w*)\s*\(",
     True, "forte", "I/O", "I/O fichier dans une boucle", "Un StreamWriter/Reader ouvert une fois"),
    ("IO-LOOP", {"java"}, r"new\s+File(Writer|Reader|InputStream|OutputStream)\s*\(|Files\.(write|readAllLines|readString)\s*\(",
     True, "forte", "I/O", "I/O fichier dans une boucle", "Un flux bufferisé ouvert une fois"),
    ("IO-SYNC", {"js"}, r"\bfs\.\w+Sync\s*\(", False, "faible", "I/O",
     "I/O synchrone : bloque la boucle d'événements si appelée dans un handler",
     "Version async, ou lecture unique au démarrage"),
    ("IO-READALL", {"python"}, r"\b(f|fh|fp|fichier|file|fd)\w*\.(readlines|read)\s*\(\s*\)", False, "faible", "Mémoire",
     "Lecture intégrale du fichier en mémoire", "Itérer ligne à ligne si le fichier peut être gros"),
    ("IO-READALL", {"csharp"}, r"File\.(ReadAllText|ReadAllLines|ReadAllBytes)\s*\(", False, "faible", "Mémoire",
     "Lecture intégrale du fichier en mémoire", "File.ReadLines / StreamReader si gros fichier"),
    ("IO-READALL", {"java"}, r"Files\.(readAllLines|readAllBytes|readString)\s*\(", False, "faible", "Mémoire",
     "Lecture intégrale du fichier en mémoire", "Files.lines / BufferedReader si gros fichier"),

    # --- SQL ---
    ("SQL-STAR", {"sql", "python", "js", "php", "csharp", "java"}, r"(?i)\bselect\s+\*\s+from\b",
     False, "moyenne", "BDD", "SELECT * : colonnes inutiles transférées", "Lister les colonnes utiles"),
    ("SQL-LIKE", {"sql", "python", "js", "php", "csharp", "java"}, r"(?i)\blike\s+['\"]%",
     False, "faible", "BDD", "LIKE '%...' : index B-tree inutilisable", "Recherche plein texte / trigram si fréquent"),
    ("SQL-FUNC-COL", {"sql", "python", "js", "php", "csharp", "java"}, r"(?i)\bwhere\s+(lower|upper|year|month|date|cast|substring)\s*\(",
     False, "faible", "BDD", "Fonction sur colonne dans WHERE : index ignoré", "Réécrire en plage ou index fonctionnel"),

    # --- ORM : chargement complet / mauvais comptage ---
    ("ORM-ALL", {"python"}, r"\.objects\.all\(\)\s*:?\s*$|len\(\s*\w+\.objects\.", False, "moyenne", "BDD",
     "Chargement complet d'une table / len() sur queryset", ".iterator(), pagination, .count()"),
    ("ORM-ALL", {"php"}, r"::all\(\)", False, "moyenne", "BDD",
     "Model::all() charge toute la table", "Pagination, chunk(), cursor(), colonnes ciblées"),
    # --- API : pagination, cache HTTP, logs (RGESN Backend, creedengo EC13/EC24) ---
    ("NO-PAGINATION", {"js"}, r"\.(findMany|findAll)\(\s*\)|\.find\(\s*(\{\s*\})?\s*\)\s*[;)]|\.find\(\s*\{\s*\}\s*\)",
     False, "moyenne", "BDD", "Liste chargée sans limite : la réponse grossit avec la base",
     "Pagination (take/skip, limit, curseur) et champs sélectionnés"),
    ("NO-PAGINATION", {"csharp"}, r"_?\w*(db|context|Context)\.\w+\.(ToList|ToListAsync)\(\)", False, "moyenne", "BDD",
     "Table entière matérialisée sans filtre ni limite", "Where + Skip/Take, projection Select"),
    ("NO-PAGINATION", {"java"}, r"\.findAll\(\s*\)", False, "moyenne", "BDD",
     "findAll() sans Pageable : toute la table", "findAll(Pageable) / Slice, projection DTO"),
    ("NO-PAGINATION", {"php"}, r"->get\(\s*\)\s*;", False, "faible", "BDD",
     "Requête ->get() sans limite (vérifier la taille possible)", "paginate() / cursorPaginate() / limit()"),
    ("NO-CACHE", {"js", "python", "php", "csharp", "java"}, r"(?i)(cache[\"'\s:=-]*(control)?[\"'\s:,=]*[\"']?\s*(no-store|no-cache)|cache\s*:\s*[\"']no-store)",
     False, "faible", "Réseau", "Cache HTTP désactivé : chaque visite retélécharge la ressource",
     "Cache-Control: max-age + ETag pour les ressources stables ; no-store seulement pour le sensible"),
    ("CACHE-UNBOUNDED", {"python"}, r"(@\s*(functools\.)?lru_cache\(\s*maxsize\s*=\s*None\s*\)|@\s*(functools\.)?cache\s*$)", False, "faible", "Mémoire",
     "Cache sans limite de taille : la mémoire grossit avec le nombre de clés distinctes (fuite lente)",
     "lru_cache(maxsize=1024) (ou une taille adaptée) ; vérifier que les arguments restent peu variés"),
    ("LOG-DEBUG", {"python"}, r"basicConfig\([^)]*level\s*=\s*logging\.DEBUG|setLevel\(\s*logging\.DEBUG", False, "faible", "I/O",
     "Logs DEBUG activés : volume d'écriture et de stockage", "INFO/WARNING en production, rotation et durée de rétention"),
    ("LOG-DEBUG", {"js"}, r"level\s*:\s*[\"'](debug|silly|trace)[\"']", False, "faible", "I/O",
     "Logs debug activés : volume d'écriture et de stockage", "info/warn en production, rotation et rétention"),
    ("LOG-DEBUG", {"csharp"}, r"SetMinimumLevel\(\s*LogLevel\.(Debug|Trace)", False, "faible", "I/O",
     "Logs Debug/Trace activés : volume d'écriture et de stockage", "Information/Warning en production"),
    ("ORM-COUNT", {"csharp"}, r"\.Count\(\)\s*>\s*0|\.ToList\(\)\.(Count|Where|First|Any)", False, "moyenne", "BDD",
     "Matérialisation/comptage inutile", "Any() ; filtrer avant ToList()"),
    ("ORM-COUNT", {"php"}, r"->get\(\)->count\(\)|->(\w+)->count\(\)", False, "moyenne", "BDD",
     "Chargement d'une collection pour la compter", "->count() en SQL ou withCount()"),

    # --- Attente active / polling ---
    ("BUSY-WAIT", {"python"}, r"\btime\.sleep\s*\(\s*0?\.\d+|\btime\.sleep\s*\(\s*[0-2]\s*\)", True, "moyenne", "CPU",
     "Attente active (sleep court en boucle)", "Événement, file de messages, asyncio.Event"),
    ("BUSY-WAIT", {"csharp"}, r"Thread\.Sleep\s*\(|Task\.Delay\s*\(\s*\d{1,3}\s*\)", True, "moyenne", "CPU",
     "Attente active (sleep court en boucle)", "TaskCompletionSource, Channel<T>, événements"),
    ("BUSY-WAIT", {"java"}, r"Thread\.sleep\s*\(", True, "moyenne", "CPU",
     "Attente active (sleep en boucle)", "CountDownLatch, BlockingQueue, CompletableFuture"),
    ("POLLING", {"js"}, r"setInterval\s*\(", False, "faible", "Réseau",
     "setInterval : vérifier qu'il ne sert pas à du polling et qu'il est nettoyé",
     "SSE/WebSocket, backoff, clearInterval au démontage"),
    ("BLOCKING-ASYNC", {"csharp"}, r"\.(Result|Wait\(\))\b", False, "faible", "CPU",
     ".Result/.Wait() bloquent un thread", "await"),

    # --- Front ---
    ("IMG-LAZY", {"html", "js", "php"}, r"<img\b(?![^>]*\bloading\s*=)[^>]*>", False, "faible", "Front",
     "<img> sans loading=\"lazy\" (si hors écran au chargement)", "loading=\"lazy\" + width/height"),
    ("IMG-SIZE", {"html", "js", "php"}, r"<img\b(?![^>]*\bwidth\s*=)[^>]*>", False, "faible", "Front",
     "<img> sans dimensions : décalages de mise en page", "width/height ou aspect-ratio"),
    ("HEAVY-IMPORT", {"js"}, r"""import\s+(\*\s+as\s+)?_?\w*\s+from\s+['"](lodash|moment|jquery|rxjs)['"]|require\(\s*['"](lodash|moment)['"]\s*\)""",
     False, "moyenne", "Front", "Import d'une bibliothèque lourde entière", "Import ciblé ou API native"),
    ("AUTOPLAY", {"html", "js", "php"}, r"<video\b[^>]*\bautoplay", False, "moyenne", "Front",
     "Vidéo en lecture automatique", "Pas d'autoplay, preload=\"none\""),
    ("USEEFFECT-NODEPS", {"js"}, r"useEffect\(\s*(async\s*)?\(\)\s*=>\s*\{[^}]*\bfetch\b[^}]*\}\s*\)", False, "forte", "Réseau",
     "useEffect avec fetch sans tableau de dépendances : requête à chaque rendu", "Ajouter [] ou les dépendances"),

    # --- Invariant recalculé dans la condition de boucle ---
    ("LOOP-INVARIANT", {"php"}, r"\bfor\s*\([^;]*;[^;]*\b(count|sizeof|strlen)\s*\(", False, "faible", "CPU",
     "Fonction recalculée à chaque tour dans la condition du for", "Calculer avant la boucle ou foreach"),
    ("LOOP-INVARIANT", {"java"}, r"\bfor\s*\([^;]*;[^;]*\.size\(\)\s*;", False, "faible", "CPU",
     "size() appelé à chaque tour dans la condition du for", "Variable locale ou for-each"),

    # --- Logs ---
    ("LOG-LOOP", {"js"}, r"\bconsole\.(log|debug|info)\s*\(", True, "faible", "I/O",
     "Log dans une boucle", "Supprimer ou agréger hors boucle"),
    ("LOG-LOOP", {"python"}, r"^\s*print\s*\(", True, "faible", "I/O",
     "print dans une boucle", "logging avec niveau, ou agréger"),
]

# Correspondance avec les référentiels reconnus :
# - creedengo (ex-ecoCode, Green Code Initiative) : règles ECxx, renommées GCIxx dans creedengo ;
# - RGESN 2024 (Arcep/ARCOM) : thématique du référentiel concernée.
REFERENCES = {
    "NET-LOOP": "RGESN Backend",
    "NET-NEWCLIENT": "RGESN Backend",
    "DB-LOOP": "creedengo EC72/GCI72, EC1/GCI1 (Spring) · RGESN Backend",
    "DB-SAVE-LOOP": "creedengo EC72/GCI72 · RGESN Backend",
    "STR-CONCAT": "creedengo EC75/GCI75 · RGESN Backend",
    "LIN-SEARCH": "RGESN Backend",
    "AWAIT-LOOP": "RGESN Backend",
    "REGEX-LOOP": "creedengo EC77/GCI77 (Java) · RGESN Backend",
    "ALLOC-LOOP": "RGESN Backend",
    "CLONE-JSON": "RGESN Frontend",
    "IO-LOOP": "RGESN Backend",
    "IO-SYNC": "RGESN Backend",
    "IO-READALL": "RGESN Backend",
    "SQL-STAR": "creedengo EC74/GCI74 · RGESN Backend",
    "SQL-LIKE": "RGESN Backend",
    "SQL-FUNC-COL": "RGESN Backend",
    "ORM-ALL": "creedengo EC24/GCI24, EC13/GCI13 (pagination) · RGESN Backend",
    "ORM-COUNT": "RGESN Backend",
    "LOOP-INVARIANT": "creedengo EC3/GCI3, EC69/GCI69",
    "BUSY-WAIT": "RGESN Backend",
    "POLLING": "RGESN Frontend",
    "BLOCKING-ASYNC": "RGESN Backend",
    "IMG-LAZY": "RGESN Contenus / Frontend",
    "IMG-SIZE": "RGESN Contenus / Frontend",
    "HEAVY-IMPORT": "creedengo EC9/GCI9 · RGESN Frontend",
    "AUTOPLAY": "creedengo EC36/GCI36 · RGESN Contenus",
    "USEEFFECT-NODEPS": "RGESN Frontend",
    "LOG-LOOP": "RGESN Backend",
    "NO-PAGINATION": "creedengo EC13/GCI13, EC24/GCI24 · RGESN Backend",
    "NO-CACHE": "RGESN Backend / Frontend",
    "CACHE-UNBOUNDED": "creedengo EC89 · RGESN Backend",
    "FK-LAZY": "creedengo EC72/GCI72 · RGESN Backend",
    "LOG-DEBUG": "RGESN Backend (rétention des données)",
    "NESTED-LOOP": "RGESN Backend",
}

COMPILED = [(rid, langs, re.compile(rx), loop, grav, cat, msg, fix)
            for rid, langs, rx, loop, grav, cat, msg, fix in RULES]


# Si la règle de gauche touche une ligne, les règles de droite sont redondantes.
MASQUES = {
    "NET-LOOP": ["DB-LOOP", "LIN-SEARCH", "AWAIT-LOOP"],
    "DB-SAVE-LOOP": ["DB-LOOP"],
    "DB-LOOP": ["LIN-SEARCH"],
}


def langage_de(chemin):
    nom = chemin.lower()
    if nom.endswith(".blade.php"):
        return "php"
    return EXTENSIONS.get(os.path.splitext(nom)[1])


def strip_comment(ligne, lang):
    """Retire grossièrement les commentaires de fin de ligne."""
    s = ligne.strip()
    if lang == "python" and s.startswith("#"):
        return ""
    if lang in ("js", "php", "csharp", "java") and (s.startswith("//") or s.startswith("*") or s.startswith("/*")):
        return ""
    if lang == "sql" and s.startswith("--"):
        return ""
    return ligne


def lignes_en_boucle(lignes, lang):
    """Renvoie, pour chaque ligne, la profondeur de boucle (0 = hors boucle)."""
    prof = [0] * len(lignes)
    if lang == "python":
        pile = []  # indentations des en-têtes de boucle
        for i, l in enumerate(lignes):
            if not l.strip() or l.strip().startswith("#"):
                prof[i] = len(pile)
                continue
            indent = len(l) - len(l.lstrip())
            while pile and indent <= pile[-1]:
                pile.pop()
            prof[i] = len(pile)
            if LOOP_START["python"].search(l):
                pile.append(indent)
            # compréhensions sur une ligne : [f(x) for x in ...]
            elif re.search(r"[\[\(\{].*\bfor\b.+\bin\b", l):
                prof[i] = max(prof[i], len(pile) + 1)
        return prof
    kw, call = LOOP_KW.get(lang), LOOP_CALL.get(lang)
    if kw is None:
        return prof
    depth = 0
    pile = []          # (profondeur de base, "kw" | "call")
    attente = False    # boucle sans accolade sur sa ligne : le corps suit
    for i, l in enumerate(lignes):
        code = strip_comment(l, lang)
        code = re.sub(r"(\"([^\"\\]|\\.)*\"|'([^'\\]|\\.)*')", '""', code)
        s = code.strip()
        if attente and s.startswith("{"):
            pile.append((depth, "kw"))       # style Allman : accolade sur la ligne suivante
            attente = False
        prof[i] = len(pile) + (1 if attente else 0)
        attente = False
        ouvre_kw = bool(kw.search(code))
        ouvre_call = bool(call.search(code))
        if ouvre_kw or ouvre_call:
            prof[i] = len(pile) + 1          # le corps peut être sur la même ligne
            pile.append((depth, "kw" if ouvre_kw else "call"))
        for c in code:
            if c in "{(":
                depth += 1
            elif c == "}":
                depth -= 1
                while pile and depth <= pile[-1][0]:
                    pile.pop()
            elif c == ")":
                depth -= 1
                while pile and pile[-1][1] == "call" and depth <= pile[-1][0]:
                    pile.pop()
        if ouvre_kw and pile and pile[-1][1] == "kw" and depth <= pile[-1][0]:
            pile.pop()                       # aucune accolade ouverte : corps sur la ligne suivante
            if not s.endswith(";"):
                attente = True
    return prof


# Noms déclarés comme ensembles / dictionnaires dans le fichier : un test d'appartenance dessus est O(1).
ENSEMBLES = {
    "python": re.compile(r"\b(\w+)\s*(?::[^=\n]+)?=\s*(set\(|frozenset\(|dict\(|\{)"),
    "js": re.compile(r"\b(?:const|let|var)\s+(\w+)\s*=\s*new\s+(?:Set|Map)\b"),
    "java": re.compile(r"\b(?:Set|HashSet|TreeSet|LinkedHashSet|Map|HashMap|TreeMap)\s*(?:<[^>]*>)?\s+(\w+)\s*[=;]|\b(\w+)\s*=\s*new\s+(?:Hash|Tree|LinkedHash)(?:Set|Map)\b"),
    "csharp": re.compile(r"\b(?:HashSet|Dictionary|SortedSet|ISet|IDictionary)\s*<[^>]*>\s+(\w+)\b|\b(\w+)\s*=\s*new\s+(?:HashSet|Dictionary)\b"),
    "php": re.compile(r"\$(\w+)\s*=\s*array_(?:flip|fill_keys|count_values)\("),
}


def noms_ensembles(lignes, lang):
    rx = ENSEMBLES.get(lang)
    noms = set()
    if rx:
        for l in lignes:
            for m in rx.finditer(l):
                noms.update(g for g in m.groups() if g and not g.endswith("("))
    return noms


def recherche_sur_ensemble(code, noms):
    return any(re.search(r"\b%s\b\s*(\.\s*(contains|has|includes|containsKey|Contains|ContainsKey)\s*\(|\s*\[)|\bin\s+%s\b|isset\(\s*\$%s\b"
                         % (re.escape(n), re.escape(n), re.escape(n)), code) for n in noms)


ECRITURE_PY = re.compile(r"\.(save|delete|create|get_or_create|update_or_create)\s*\(")
LECTURE_PY = re.compile(r"\.objects\.(get|filter|all|exclude|first|count|exists|values|in_bulk)\b|\.(filter|exclude|count|exists|first|get)\s*\(|cursor\.execute|session\.(query|execute)")


def lignes_entete_for(lignes):
    """Indices des lignes d'un `for ... in (...)` écrit sur plusieurs lignes (itérable évalué une fois)."""
    res, i = set(), 0
    while i < len(lignes):
        l = strip_comment(lignes[i], "python") or ""
        if re.match(r"\s*for\s+.+\s+in\b", l):
            prof_par = l.count("(") + l.count("[") + l.count("{") - l.count(")") - l.count("]") - l.count("}")
            j = i
            while prof_par > 0 and j + 1 < len(lignes):
                j += 1
                lj = strip_comment(lignes[j], "python") or ""
                prof_par += lj.count("(") + lj.count("[") + lj.count("{") - lj.count(")") - lj.count("]") - lj.count("}")
                res.add(j)
            i = j
        i += 1
    return res


def analyser_fichier(chemin):
    lang = langage_de(chemin)
    if lang is None:
        return []
    try:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            lignes = f.read().splitlines()
    except OSError:
        return []
    prof = lignes_en_boucle(lignes, lang)
    ensembles = noms_ensembles(lignes, lang)
    constats = []
    entetes = lignes_entete_for(lignes) if lang == "python" else set()
    for i, ligne in enumerate(lignes):
        code = strip_comment(ligne, lang)
        if not code.strip():
            continue
        hits = {}
        for rid, langs, rx, loop, grav, cat, msg, fix in COMPILED:
            if lang not in langs or rid in hits:
                continue
            if loop and (prof[i] == 0 or i in entetes):
                continue  # l'itérable d'un `for` est évalué une seule fois : ce n'est pas le corps de la boucle
            if loop and lang == "python":
                comp = re.search(r"\bfor\s+\w+(?:\s*,\s*\w+)*\s+in\s", code)
                if comp and prof[i] == 1 and re.search(r"[\[({]\s*\S.*\bfor\s", code):
                    itere = re.match(r"(.*?)(\s+if\s|[\])}]\s*$|$)", code[comp.end():])
                    hors_iterable = code[:comp.start()] + " " + code[comp.end() + (itere.end(1) if itere else 0):]
                    if not rx.search(hors_iterable):
                        continue  # la requête n'est que dans l'itérable de la compréhension : évaluée une fois
            if rx.search(code):
                hits[rid] = (grav, cat, msg, fix)
        if "LIN-SEARCH" in hits and ensembles and recherche_sur_ensemble(code, ensembles):
            del hits["LIN-SEARCH"]  # recherche sur un set / dict déclaré dans le fichier : O(1)
        # une même ligne ne doit pas produire plusieurs constats redondants
        for fort, faibles in MASQUES.items():
            if fort in hits:
                for f in faibles:
                    hits.pop(f, None)
        if "greenskill: ignore" in ligne or "greenskill-ignore" in ligne:
            continue  # faux positif assumé par l'équipe, documenté dans le code
        for rid, (grav, cat, msg, fix) in hits.items():
            if rid == "DB-LOOP" and lang == "python" and ECRITURE_PY.search(code) and not LECTURE_PY.search(code):
                grav = "moyenne"  # écriture par objet : souvent voulue (signaux, historique) ; bulk_* seulement si équivalent
                msg = "Écriture en base dans une boucle : une requête par objet (à valider : signaux, historique, validation)"
                fix = "bulk_create / bulk_update / update() si les effets de bord (signaux, save() surchargé) ne sont pas nécessaires"
            constats.append({
                "reference": REFERENCES.get(rid, ""),
                "fichier": chemin, "ligne": i + 1, "regle": rid, "gravite": grav,
                "categorie": cat, "message": msg, "correction": fix,
                "extrait": ligne.strip()[:160],
            })
    # Django/SQLAlchemy : accès à une relation sur chaque élément d'un QuerySet sans préchargement
    if lang == "python" and not re.search(r"select_related|prefetch_related|joinedload|selectinload", "\n".join(lignes)):
        variables = {}
        for i, ligne in enumerate(lignes):
            m = re.match(r"\s*for\s+(\w+)\s+in\s+[\w.]+\.objects\.(?:all|filter|exclude)\(", ligne)
            if m:
                variables[m.group(1)] = i
        for i, ligne in enumerate(lignes):
            code = strip_comment(ligne, "python")
            if prof[i] == 0 or "greenskill: ignore" in ligne or "greenskill-ignore" in ligne:
                continue
            for var, debut in variables.items():
                if i > debut and re.search(r"\b%s\.(?!objects\b)\w+\.(?!objects\b)\w+" % re.escape(var), code) \
                        and not any(c["ligne"] == i + 1 and c["regle"] == "DB-LOOP" for c in constats):
                    constats.append({
                        "reference": REFERENCES["FK-LAZY"],
                        "fichier": chemin, "ligne": i + 1, "regle": "FK-LAZY", "gravite": "moyenne", "categorie": "BDD",
                        "message": f"Accès à une relation de « {var} » dans la boucle : une requête par élément si la clé étrangère n'est pas préchargée",
                        "correction": "select_related('relation') (clé étrangère) ou prefetch_related('relation') (liste)",
                        "extrait": ligne.strip()[:160]})
                    break
    # boucles imbriquées (O(n²) potentiel)
    for i, ligne in enumerate(lignes):
        if prof[i] >= 2 and i > 0 and prof[i - 1] < prof[i]:
            prec = strip_comment(lignes[i - 1], lang) or ""
            if any(r.get(lang) and r[lang].search(prec) for r in (LOOP_START, LOOP_KW)):
                constats.append({
                    "reference": REFERENCES["NESTED-LOOP"],
                    "fichier": chemin, "ligne": i, "regle": "NESTED-LOOP", "gravite": "faible",
                    "categorie": "CPU", "message": "Boucles imbriquées : vérifier si une Map/Set ou une jointure évite O(n²)",
                    "correction": "Indexer la collection interne avant la boucle", "extrait": lignes[i - 1].strip()[:160],
                })
    return constats


def parcourir(cibles):
    for cible in cibles:
        if os.path.isfile(cible):
            yield cible
        elif os.path.isdir(cible):
            for racine, dossiers, fichiers in os.walk(cible):
                dossiers[:] = [d for d in dossiers if d not in IGNORED_DIRS and not d.startswith(".")]
                for nom in fichiers:
                    if nom.endswith((".min.js", ".map", ".lock")):
                        continue
                    chemin = os.path.join(racine, nom)
                    if langage_de(chemin):
                        yield chemin
        else:
            print(f"[greenscan] introuvable : {cible}", file=sys.stderr)


def lignes_modifiees(base):
    """{chemin absolu: {numéros de lignes ajoutées/modifiées}} d'après `git diff -U0 <base>` (+ fichiers non suivis)."""
    def git(*a):
        return subprocess.run(["git", *a], capture_output=True, text=True, timeout=30)
    racine = git("rev-parse", "--show-toplevel")
    if racine.returncode != 0:
        raise SystemExit("[greenscan] --changed-only demande un dépôt git")
    racine = racine.stdout.strip()
    res, courant = {}, None
    diff = git("diff", "-U0", "--no-color", base, "--")
    if diff.returncode != 0:
        raise SystemExit(f"[greenscan] git diff a échoué : {diff.stderr.strip()[:200]}")
    for l in diff.stdout.splitlines():
        if l.startswith("+++ "):
            courant = None if l.endswith("/dev/null") else os.path.join(racine, l[6:])
        elif l.startswith("@@") and courant:
            m = re.search(r"\+(\d+)(?:,(\d+))?", l)
            debut, n = int(m.group(1)), int(m.group(2) or 1)
            res.setdefault(courant, set()).update(range(debut, debut + n))
    for f in git("ls-files", "--others", "--exclude-standard").stdout.splitlines():
        res[os.path.join(racine, f)] = None  # fichier neuf : toutes les lignes comptent
    return res


def filtrer_modifiees(constats, modifiees):
    gardes = []
    for c in constats:
        ch = os.path.abspath(c["fichier"])
        if ch in modifiees and (modifiees[ch] is None or c["ligne"] in modifiees[ch]):
            gardes.append(c)
    return gardes


def en_sarif(constats):
    """Format SARIF 2.1.0 (onglet « Code scanning » de GitHub, éditeurs)."""
    niveau = {"forte": "error", "moyenne": "warning", "faible": "note"}
    regles = {}
    for c in constats:
        regles.setdefault(c["regle"], {"id": c["regle"], "shortDescription": {"text": c["message"]},
                                       "help": {"text": c["correction"]},
                                       "properties": {"categorie": c["categorie"], "reference": c.get("reference", "")}})
    return {"$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0", "runs": [{
        "tool": {"driver": {"name": "GreenSkill", "informationUri": "https://github.com/arkf0rest/GreenSkill",
                            "rules": list(regles.values())}},
        "results": [{"ruleId": c["regle"], "level": niveau[c["gravite"]],
                     "message": {"text": f"{c['message']} → {c['correction']}"},
                     "locations": [{"physicalLocation": {"artifactLocation": {"uri": c["fichier"].replace(os.sep, "/")},
                                                          "region": {"startLine": c["ligne"]}}}]} for c in constats]}]}


def main():
    try:  # emojis lisibles aussi sur une console Windows
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    p = argparse.ArgumentParser(description="GreenSkill : pré-détection de code énergivore")
    p.add_argument("cibles", nargs="+", help="fichiers ou dossiers")
    p.add_argument("--json", action="store_true", help="sortie JSON")
    p.add_argument("--min-gravite", choices=list(GRAVITE_ORDRE), default="faible")
    p.add_argument("--fail-on", choices=list(GRAVITE_ORDRE),
                   help="code de sortie 1 si au moins une piste de cette gravité ou plus (CI, pre-commit)")
    p.add_argument("--sarif", metavar="FICHIER", help="écrit aussi un rapport SARIF 2.1.0 (GitHub Code scanning)")
    p.add_argument("--changed-only", nargs="?", const="HEAD", metavar="BASE",
                   help="ne garde que les pistes sur les lignes modifiées depuis BASE (défaut HEAD) : PR et pre-commit")
    args = p.parse_args()

    seuil = GRAVITE_ORDRE[args.min_gravite]
    tous = []
    nb_fichiers = 0
    for chemin in parcourir(args.cibles):
        nb_fichiers += 1
        tous.extend(c for c in analyser_fichier(chemin) if GRAVITE_ORDRE[c["gravite"]] <= seuil)
    if args.changed_only:
        tous = filtrer_modifiees(tous, lignes_modifiees(args.changed_only))
    tous.sort(key=lambda c: (GRAVITE_ORDRE[c["gravite"]], c["fichier"], c["ligne"]))
    if args.sarif:
        with open(args.sarif, "w", encoding="utf-8") as f:
            json.dump(en_sarif(tous), f, ensure_ascii=False, indent=1)

    if args.json:
        json.dump({"fichiers_analyses": nb_fichiers, "constats": tous}, sys.stdout, ensure_ascii=False, indent=2)
        print()
        sys.exit(code_sortie(tous, args.fail_on))
    compte = {g: sum(1 for c in tous if c["gravite"] == g) for g in GRAVITE_ORDRE}
    print(f"GreenSkill scan : {nb_fichiers} fichier(s), {len(tous)} piste(s) "
          f"(🔴 {compte['forte']}  🟠 {compte['moyenne']}  🟢 {compte['faible']})")
    print("Pistes heuristiques : à confirmer en lisant le code.\n")
    for c in tous:
        print(f"{ICONES[c['gravite']]} {c['fichier']}:{c['ligne']}  [{c['regle']} · {c['categorie']}] {c['message']}")
        print(f"     › {c['extrait']}")
        print(f"     ↳ {c['correction']}" + (f"   [{c['reference']}]" if c.get("reference") else ""))
    code = code_sortie(tous, args.fail_on)
    if code:
        print(f"\n✗ Échec : pistes de gravité « {args.fail_on} » ou plus. "
              "Corrigez-les ou marquez un faux positif avec le commentaire « greenskill: ignore ».")
    sys.exit(code)


def code_sortie(constats, fail_on):
    if not fail_on:
        return 0
    seuil = GRAVITE_ORDRE[fail_on]
    return 1 if any(GRAVITE_ORDRE[c["gravite"]] <= seuil for c in constats) else 0


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:  # sortie coupée par `head`, `less`… : pas une erreur
        sys.stderr.close()
