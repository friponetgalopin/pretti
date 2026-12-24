# STACK.md — la stack technique

Une seule façon de faire, pensée pour du code généré par l'IA mais lisible et maintenable par un humain.
En cas de doute : la décision par défaut (§5) sans demander. Ce qui n'est pas dans ce document n'existe pas
dans la stack : le demander avant de l'ajouter, puis l'écrire dans `COLLABORATION.md`.

Tout ce qui est ici, nous le connaissons, savons le lire et savons qu'il tient la charge. Ce n'est pas une
limite à l'imagination : si une solution sort complètement de ce cadre (autre lib, service, langage, architecture)
mais colle nettement mieux au besoin, la proposer en deux ou trois phrases, avec ce qu'elle apporte et ce qu'elle
coûte ; si on est d'accord, on part dessus. Pas une alternative à chaque tâche, la stack couvre déjà beaucoup :
seulement pour ne pas passer à côté de la solution qui change tout.

Source : dépôt `friponetgalopin/boilerplate`. Chaque projet en a une copie ; la mettre à jour avec
`python3 scripts/init_project.py --mettre-a-jour <chemin du boilerplate>`.

**Sommaire** — 1 Règles · 2 Briques · 3 Arborescence · 4 Commandes · 5 Décisions par défaut · 6 Façon de travailler
· 7 Avant de conclure · 8 Backend · 9 Frontend · 10 Libs JS · 11 PWA et notifications · 12 Mobile · 13 Déploiement
· 14 VPS · 15 Tests · 16 Code IA lisible · 17 Créer un projet

## 1. Règles non négociables

1. **Le serveur rend du HTML.** Interactions par fragments HTMX. JSON seulement pour les 2-3 appels faits en JS
   (abonnement push, pont natif) et sous `/api/`.
2. **Aucun build pour le web.** Pas de Node, npm, bundler, TypeScript, Tailwind ni préprocesseur. CSS pur, JS
   natif. Seule exception : le dossier `mobile/` (Capacitor), qui ne contient jamais de code web.
3. **Tout est local.** htmx, Alpine (build CSP), polices, libs : figés dans `vendor.toml`, servis par l'app.
   Jamais de CDN : la CSP stricte (`default-src 'self'`) le bloquerait de toute façon.
4. **Monolithe** : un paquet `app/`, SQLite sans ORM, fichiers sur disque. Ni Redis, ni file de tâches, ni Docker.
5. **Données hors du code** (`<P>_DATA_DIR`). Migrations **additives** uniquement. Un déploiement ne touche
   jamais `data/`.
6. **Mobile d'abord** : chaque écran conçu et vérifié en 390 × 844, puis 1280 × 800.
7. **Une tâche = une commande `uv run …`**, identique sous Windows, macOS, Linux.
8. **Chaque route a un test** ; `uv run check` vert avant tout push (le garde-fou refuse le push sinon).
9. **Lisible avant d'être malin** : fichiers < 400 lignes (testé), noms explicites, commentaires en français qui
   disent *pourquoi*, duplication tolérée jusqu'au 3ᵉ usage, aucune abstraction « au cas où ».
10. **Pas de style ni de JS dans le HTML** : ni `style=`, ni `onclick=`, ni `hx-on`, ni `<script>` inline
    (testé et bloqué par le garde-fou). Le comportement vit dans des composants nommés de `app.js`.
11. **La moindre donnée un peu personnelle** (nom, e-mail, téléphone, adresse, lieu, photo, note, santé, habitudes…)
    → **verrou par code d'accès dès la première version, avant tout autre écran** : un code de 6 caractères
    (majuscules et chiffres) demandé pour accéder à absolument tout, 5 essais ratés par IP → blocage 15 min
    (§8, « Verrou par code d'accès »). Pas de vraie authentification en v0, mais rien d'ouvert à tous.

## 2. Briques

| Rôle | Choix |
|---|---|
| Python | 3.12+, géré par **uv** (`uv.lock` commité, `uv sync --frozen`) |
| Web | FastAPI · uvicorn · Jinja2 · python-multipart |
| Interactions | **htmx 2** + **Alpine 3, build CSP** (`@alpinejs/csp`) |
| Style | **CSS pur** : `@layer`, variables (tokens), imbrication native ; un fichier, découpé par couche au-delà de 400 lignes |
| Données | SQLite (`sqlite3` standard, WAL, clés étrangères), FTS5 pour la recherche |
| Libs JS ponctuelles | « îlots » figés dans `vendor.toml` (SortableJS, uPlot, extension SSE…) → §10 Libs JS |
| Qualité | ruff (lint + format) · pytest + httpx · Playwright (captures) |
| Mobile | **Capacitor + Ionic core** dans `mobile/`, app qui charge le site en ligne → §12 Mobile |
| Prod | VPS Ubuntu · Caddy · systemd · GitHub Actions (organisation `friponetgalopin`) → §13 Déploiement |

## 3. Arborescence d'un projet

```
CLAUDE.md                ← point d'entrée de Claude : renvoie vers les autres fichiers, règles de conversation
STACK.md                 ← ce document (copie du boilerplate, mise à jour par script)
PITCH.md                 ← fiche projet : problème, pour qui, version minimale, fini quand, hors scope
TODO.md                  ← liste cochable, charge en taille de tee-shirt
COLLABORATION.md         ← journal de tout ce qui est fait et décidé (ne pas se reposer deux fois la même question)
REVIEW.md                ← retours d'utilisation de l'autre personne, semaine par semaine
pyproject.toml  uv.lock  vendor.toml  vendor.lock  stack.toml  README.md  .gitignore
app/
  config.py              ← variables <P>_* et défauts de dev (seule source de config)
  db.py                  ← SCHEMA, _migrate(), connect/get_db/transaction, settings
  web.py                 ← templates, static() versionné, render(), filtres (date_fr)
  main.py                ← app, en-têtes CSP/cache, erreurs, /healthz, /healthz/lb, robots, manifest, /sw.js
  cli.py                 ← `uv run <p> serve|init|…` (prod)
  tasks.py vendoring.py  ← tâches de dev (uv run dev|check|…)
  auth.py                ← si connexion (voir §8)
  routes/                ← un fichier par zone : public.py, admin.py, api.py…
  templates/             ← base.html, macros.html, <écran>.html, partials/_<bloc>.html, admin/
  static/css/app.css  static/js/app.js  static/js/sw.js  static/vendor/  static/fonts/  static/icons/
tests/                   ← conftest.py, test_<zone>.py, test_migration.py, test_rules.py
.github/workflows/deploy.yml  ← quelques lignes, appelle le workflow commun du boilerplate
.claude/                 ← garde-fou (hooks/garde_fou.py) branché par settings.json
scripts/init_project.py  ← initialisation du projet et mise à jour depuis le boilerplate
mobile/                  ← seulement si app iOS/Android (Capacitor) ; seul endroit où npm existe
```

Nom du projet `<p>` : `[a-z][a-z0-9]{1,29}`, jamais un nom déjà pris sur le VPS (`admin`, `sudo`, `staff`, `www`… :
refusés par `init_project.py` et stack-deploy ; `admin` donnerait même `sudo` sous Ubuntu). Il sert de nom de dépôt
GitHub, d'utilisateur Linux, de service, de paquet et de sous-domaine. **Sauf mention contraire, le sous-domaine est
le nom du dépôt** : `friponetgalopin/<p>` → `https://<p>.<STACK_DOMAIN>` (`ebgn.fr` par défaut, couvert par le DNS
joker). Un autre domaine seulement si on le demande, avec `domain` dans `stack.toml` (ex. le dépôt `monitoring` servi
sur admin.ebgn.fr). Préfixe des variables : `<P>_` (majuscules).

## 4. Commandes

| Commande | Où | Effet |
|---|---|---|
| `uv run dev` | machine | http://localhost:8000, rechargement auto, HTTP, données dans `./data` (`PORT=8010 uv run dev`) |
| `uv run check` | machine, CI | ruff check + ruff format --check + pytest (dont `test_rules.py`) |
| `uv run test -k x` | machine | tests seuls, arguments passés à pytest |
| `uv run fmt` | machine | corrections automatiques (ruff) |
| `uv run shot /a /b` | machine | captures 390×844 et 1280×800 dans `shots/` (à regarder avant de conclure) |
| `uv run vendor` | machine | télécharge/vérifie les libs figées ; `--sha <url>` pour en ajouter une |
| `uv run icons` | machine | PNG PWA/iOS depuis `app/static/icons/icon.svg` |
| `uv run <p> init` | partout | crée/migre la base (lancé à chaque déploiement) |
| `git push` | branche par défaut | tests puis mise en ligne sans coupure (~40 s) ; autre branche : tests seuls |
| Run workflow | GitHub, téléphone | redéployer sans commit |
| `git revert` + push | — | retour arrière |
| `stack-deploy <p>` | VPS (root) | ce que la CI appelle ; utilisable à la main |

Service worker et notifications exigent HTTPS **sauf sur localhost** : sur téléphone en Wi-Fi (`http://IP:8000`),
la page marche, pas les notifications → tunnel HTTPS (Tailscale Serve, cloudflared) ou la prod.

## 5. Décisions par défaut (appliquer sans demander)

| Sujet | Décision |
|---|---|
| Données personnelles en v0 | **verrou par code d'accès** sur tout le site : 6 caractères `[A-HJ-NP-Z2-9]`, 5 essais ratés / IP → 15 min de blocage, cookie 1 an (§8) |
| Authentification | **aucune en v0**, sauf si PITCH.md le demande (le verrou par code n'en est pas une : il ne sait pas qui est qui) |
| Auth si demandée, interne | prénom choisi dans une liste, derrière le verrou par code ; admin = second code long |
| Auth si demandée, publique | lien magique par e-mail (SMTP), cookie de session signé ; jamais de mot de passe maison |
| Sécurité si public | jeton CSRF HMAC sur les POST, 5 essais de connexion / 15 min / IP, taille max des requêtes, CSP stricte |
| Identifiants | entiers auto-incrémentés, jamais utilisés comme secret ; jeton aléatoire pour les liens partageables |
| Dates | stockées en ISO (`TEXT`), affichées en français (`date_fr`) ; fuseau `<P>_TZ`, calculs via `datetime.now(TZ)` |
| Argent | centimes en `INTEGER` |
| Formulaires | validation serveur, re-rendu avec message (400), `303` après succès |
| Suppression | confirmation (`hx-confirm`), suppression réelle |
| Listes longues | « Voir plus » (`hx-get ?page=n`, `hx-swap="beforeend"`), pas de pagination numérotée |
| Images | upload → Pillow → WebP ≤ 1000 px, nom `uuid4().hex`, dans `DATA_DIR/uploads` |
| Textes | langue de la fiche ; tutoiement si interne |
| Erreurs | toast pour HTMX (texte court), page `erreur.html` sinon ; jamais de trace affichée |
| Temps réel | polling HTMX (5 s) si l'enjeu n'est pas réellement temps réel ; SSE pour un flux serveur → page ; WebSocket pour l'échange dans les deux sens à faible latence (§8) |
| Tâches planifiées | timers systemd déclarés dans `stack.toml` → commande `uv run <p> …` ; « du jour » calculé à l'appel plutôt que par tâche |
| Indexation | interne → `public = false` dans stack.toml (robots Disallow + noindex) |
| Logs | stdout (journald), pas de fichier de log |
| Alertes | ntfy pour ce qui demande d'agir vite, e-mail pour ce qui est grave ou à garder (voir §14) |
| Dépôts | publics dans l'organisation `friponetgalopin` (secrets d'organisation) ; privé = secrets par dépôt |

## 6. Façon de travailler

**Par fonctionnalité** : décrire l'écran (URL + ce qu'on y fait) → test → route → gabarit → `uv run check` →
`uv run shot` regardé → une fonctionnalité = un commit, message en français qui dit pourquoi.

**Design** : partir du brief de la fiche ; tokens d'abord (`@layer tokens`), puis composants, puis un écran de
référence. Une couleur, un rayon ou une police en dur hors des tokens = erreur.

**À deux, par semaines** : semaine 1, une personne construit le prototype décrit par `PITCH.md` jusqu'à son
critère « Fini quand » ; semaine 2, l'autre l'utilise et écrit ses retours dans `REVIEW.md` ; chaque retour
devient une ligne de `TODO.md`. Ce qui est fait et décidé va dans `COLLABORATION.md`.

**Prototype ou prod** : un essai jetable va sous `/lab/…` (non lié, non testé, supprimé ensuite) ; tout ce qui
touche des utilisateurs ou des données suit toutes les règles (voir §16 Code IA lisible).

## 7. Avant de conclure (checklist)

```
[ ] uv run check vert ; uv run shot des écrans touchés, regardés en 390×844 et 1280×800
[ ] chaque écran : états vide / chargement / erreur / succès ; focus visible ; cibles ≥ 44 px
[ ] chaque nouvelle route : test nominal + test de refus ; chaque migration : test depuis l'ancien schéma
[ ] donnée personnelle quelque part ? le verrou par code d'accès est en place et testé (§1 règle 11, §8)
[ ] aucune lib ajoutée hors vendor.toml ; aucun style/JS inline ; aucun fichier > 400 lignes
[ ] COLLABORATION.md (ce qui a été fait et décidé) et TODO.md (coché, ajouté) à jour
[ ] stack.toml à jour si domaine, alias, timers ou visibilité changent
```

## 8. Backend : routes, base, formulaires, auth, sécurité, intégrations

### Configuration

`app/config.py` lit uniquement `os.environ.get("<P>_X", défaut)` ; aucune autre source. Défauts = dev.
En prod, stack-deploy pose `<P>_DATA_DIR`, `<P>_PORT`, `<P>_BASE_URL`, `<P>_PUBLIC` ; les secrets applicatifs
(SMTP, Stripe, APNs…) vont dans `/home/<p>/env` (root:<p>, 640), lu par l'unité systemd (voir deploy).
Secret généré par l'app (codes d'accès, clés VAPID, clé de signature) : créé au premier `init`, stocké dans
`settings`, jamais imprimé hors terminal interactif (`if sys.stdout.isatty()`).

### Base SQLite

- Une connexion par requête : `conn=Depends(db.get_db)`. `row_factory=sqlite3.Row`. Requêtes paramétrées `?`
  uniquement, jamais de f-string avec une valeur venant de l'utilisateur.
- Autocommit (`isolation_level=None`) : une écriture simple est immédiate ; plusieurs écritures liées →
  `with db.transaction(conn): …` (BEGIN IMMEDIATE / COMMIT / ROLLBACK).
- Types : id `INTEGER PRIMARY KEY AUTOINCREMENT` · dates `TEXT` ISO (`YYYY-MM-DD`, `datetime('now')` en UTC)
  · booléens `INTEGER 0/1` · argent en centimes `INTEGER` · JSON en `TEXT` · `created_at TEXT NOT NULL DEFAULT (datetime('now'))`.
- Clés étrangères déclarées (`REFERENCES t(id) ON DELETE CASCADE`) et index sur les colonnes filtrées.
- **Schéma** : `SCHEMA` = `CREATE TABLE IF NOT EXISTS …`. **Évolution** dans `_migrate()` : `ALTER TABLE … ADD
  COLUMN` si absente (`db.columns()`), `INSERT` si ligne absente. Jamais `DROP`/`RENAME` : une colonne obsolète
  reste et n'est plus lue. Chaque migration a un test qui part de l'ancien schéma (`tests/test_migration.py`).
- Requêtes longues : dans une fonction nommée du module de la zone (`def items_du_jour(conn): …`), pas dans la
  route. Pas de couche « repository » générique.

```python
SCHEMA = """
CREATE TABLE IF NOT EXISTS item (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    active     INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""
```

### Routes : trois sortes, un fichier par zone (`app/routes/<zone>.py`)

```python
@router.get("/items")  # page complète
def items(request: Request, conn=Depends(db.get_db), user=Depends(require_user)):
    return render(request, "items.html", user=user, rows=list_items(conn))


@router.get("/partials/items")  # fragment HTMX : même gabarit inclus par la page
def items_partial(request: Request, q: str = "", conn=Depends(db.get_db), user=Depends(require_user)):
    return render(request, "partials/_items.html", rows=list_items(conn, q))


@router.post("/items")  # formulaire : erreur → 400 + re-rendu ; succès → 303
def create(request: Request, name: str = Form(""), conn=Depends(db.get_db), user=Depends(require_user)):
    if not name.strip():
        return render(request, "partials/_item_form.html", status_code=400, error="Le nom est obligatoire.", name=name)
    conn.execute("INSERT INTO item(name) VALUES (?)", (name.strip(),))
    if is_htmx(request):
        return render(request, "partials/_items.html", rows=list_items(conn))
    return RedirectResponse("/items", status_code=303)
```

- HTMX : une réponse 4xx/5xx n'est pas insérée par défaut ; pour ré-afficher un formulaire en erreur, renvoyer
  **200** avec le formulaire et le message, ou configurer `hx-target-error` via l'extension response-targets
  (îlot vendor). Le défaut de la stack : **formulaire en erreur = 200 + message** pour HTMX, 400 sans HTMX.
- Rediriger depuis HTMX : en-tête `HX-Redirect: /url` (réponse 200). Rafraîchir un autre bloc : `HX-Trigger: nom`
  et `hx-trigger="nom from:body"` sur le bloc.
- 404 : `raise HTTPException(404)` ; le gestionnaire de main.py rend `erreur.html` (ou un texte court pour HTMX).

### Formulaires et validation

Validation à la main dans la route (pas de Pydantic pour les formulaires HTML) : champs `Form("")`, nettoyage
(`strip`), messages en français à côté du champ (macro `field(..., error=...)`). Les valeurs saisies sont
renvoyées pour ne rien perdre. Après succès : 303 (ou fragment mis à jour pour HTMX) + toast via `HX-Trigger`.

### Authentification

**Par défaut, aucune en v0** : pas de compte, pas d'identification, sauf si PITCH.md le demande. Seule exception
obligatoire : le verrou par code d'accès ci-dessous dès qu'une donnée personnelle existe ; il protège l'accès
sans savoir qui est qui.

**Verrou par code d'accès (obligatoire dès qu'il y a une donnée personnelle, même en v0)** — `app/acces.py`.
Pas de compte ni de mot de passe : un seul code partagé, demandé pour accéder à **tout** le site (pages,
fragments, API, fichiers envoyés). C'est la première chose à construire dans un projet concerné.

- Code : 6 caractères tirés de `ABCDEFGHJKLMNPQRSTUVWXYZ23456789` (majuscules et chiffres, sans 0/O ni 1/I pour
  éviter les confusions) avec `secrets.choice`, créé au premier `init` et stocké dans `settings.access_code` ;
  `settings.secret_key` (`secrets.token_hex(32)`) créé en même temps. Afficher le code : `uv run <p> code` (en SSH
  sur le VPS, terminal interactif seulement) ; en changer : `uv run <p> code --nouveau` (tout le monde est
  déconnecté). Saisie insensible à la casse et aux espaces.
- **Un middleware dans `main.py`** laisse passer seulement : `/code` (formulaire), `/healthz`, `/healthz/lb`,
  `/robots.txt`, `/manifest.webmanifest`, `/sw.js` et `/static/` (jamais de donnée personnelle
  dans `/static` : les fichiers envoyés sont servis par une route). Tout le reste exige le cookie `acces`, sinon :
  HTMX → `HX-Redirect: /code` ; `/api/*` → 401 JSON ; page → 303 vers `/code?next=<chemin>`.
- Cookie `acces` = `hmac(secret_key, access_code)` en hex, `HttpOnly`, `SameSite=Lax`, `Secure` si
  `config.SECURE`, 1 an ; vérifié avec `hmac.compare_digest`. Changer le code invalide tous les cookies.
- **5 essais ratés par IP → blocage 15 min** : table `attempt(ip TEXT, at TEXT)` (IP réelle :
  `request.client.host`, uvicorn tourne avec `proxy_headers` derrière Caddy). Au `POST /code` : si l'IP a ≥ 5
  échecs dans les 15 dernières minutes → 429 « Trop d'essais, réessaie dans N min » **sans vérifier le code** ;
  échec → une ligne ; réussite → on efface les lignes de l'IP, on pose le cookie, 303 vers `next` (seulement un
  chemin relatif commençant par `/`, sinon `/`). Les lignes de plus de 15 min sont supprimées au passage.
- Page `/code` : un champ (`autocomplete="one-time-code"`, `inputmode="text"`, `autocapitalize="characters"`),
  un bouton « Entrer », le message d'erreur ou de blocage ; rien d'autre (pas de nom de projet si c'est sensible).
- Tests (`tests/test_acces.py`) : sans cookie → 303 vers `/code` (page), `HX-Redirect` (HTMX), 401 (`/api`) ;
  `/healthz` et `/static` restent ouverts ; mauvais code ×5 puis bon code → 429 ; bon code → cookie puis 200 ;
  `next` externe (`//exemple.fr`) ignoré ; changer le code → l'ancien cookie ne passe plus.
- Quand un vrai besoin d'identité arrive (qui a fait quoi, droits différents) : ajouter le prénom (ci-dessous)
  ou passer à l'auth publique ; le verrou peut rester devant.

**Interne (si demandée)** — `app/auth.py`, derrière le verrou par code :
- `settings.admin_code` (long, `secrets.token_urlsafe(16)`) créé au premier `init`.
- Identification : prénom choisi dans une liste (le verrou a déjà vérifié le code) ; cookie `session` =
  `"<user_id>.<hmac(secret_key, user_id)>"`, `HttpOnly`, `SameSite=Lax`, `Secure` si `config.SECURE`, 1 an.
- `require_user` / `require_admin` : dépendances qui lèvent `LoginRequired`. Gestionnaire dans main.py :
  HTMX → `HX-Redirect: /connexion` ; `/api/*` → 401 JSON ; sinon 303 vers `/connexion?next=…`.

**Publique (si demandée)** — lien magique, jamais de mot de passe maison :
- Table `login_token(token TEXT PRIMARY KEY, email, expires_at, used INTEGER)` ; jeton `secrets.token_urlsafe(32)`,
  15 minutes, usage unique ; e-mail via `app/mail.py` ; session signée par `settings.secret_key` (HMAC).
- Suppression de compte disponible dans l'interface (obligatoire pour l'App Store si app mobile).

**Sécurité d'un site public** (en plus de la CSP stricte déjà en place) :
- CSRF : jeton HMAC(secret, session) dans un `<meta name="csrf">` ; envoyé par HTMX via
  `hx-headers='{"X-CSRF": "{{ csrf }}"}'` sur `<body>` et par les formulaires classiques en champ caché ; vérifié
  par une dépendance sur chaque POST.
- Limite de tentatives : la même table `attempt(ip, at)` que le verrou, 5 essais / 15 min / IP sur la connexion.
- Taille max : middleware qui refuse (413) un `Content-Length` > 10 Mo (ajuster pour les uploads).

### E-mails (`app/mail.py`)

SMTP standard (stdlib `smtplib`), identifiants dans `/home/<p>/env` : `<P>_SMTP_HOST`, `_PORT`, `_USER`,
`_PASSWORD`, `_FROM`. N'importe quel fournisseur SMTP transactionnel. En dev (pas de `SMTP_HOST`) : le message
est écrit dans les logs au lieu d'être envoyé. Les tests remplacent la fonction d'envoi (`monkeypatch`).

### Uploads d'images

Dépendance `pillow` (à ajouter quand le besoin apparaît, noté dans COLLABORATION.md). Pattern :
`Image.open(file).convert("RGB")`, `thumbnail((1000, 1000))`, `save(DATA_DIR/"uploads"/f"{uuid4().hex}.webp",
"WEBP", quality=82)`. Servis par une route qui vérifie les droits (`FileResponse`), jamais par `/static`.

### Paiements

Stripe Checkout (page hébergée par Stripe), sans SDK : `httpx.post("https://api.stripe.com/v1/checkout/sessions",
auth=(STRIPE_KEY, ""), data={...})` puis redirection 303 vers l'URL renvoyée. Confirmation **uniquement** par le
webhook `POST /api/stripe` : vérifier l'en-tête `Stripe-Signature` (HMAC-SHA256 de `"{t}.{corps brut}"` avec le
secret du webhook, tolérance 5 min) avant de marquer la commande payée. Clés dans `/home/<p>/env`.

### Recherche

SQLite FTS5, table externe synchronisée par triggers :
```sql
CREATE VIRTUAL TABLE IF NOT EXISTS item_fts USING fts5(name, content='item', content_rowid='id', tokenize='unicode61 remove_diacritics 2');
CREATE TRIGGER IF NOT EXISTS item_ai AFTER INSERT ON item BEGIN INSERT INTO item_fts(rowid, name) VALUES (new.id, new.name); END;
CREATE TRIGGER IF NOT EXISTS item_ad AFTER DELETE ON item BEGIN INSERT INTO item_fts(item_fts, rowid, name) VALUES ('delete', old.id, old.name); END;
CREATE TRIGGER IF NOT EXISTS item_au AFTER UPDATE ON item BEGIN INSERT INTO item_fts(item_fts, rowid, name) VALUES ('delete', old.id, old.name); INSERT INTO item_fts(rowid, name) VALUES (new.id, new.name); END;
```
Requête : `SELECT item.* FROM item_fts JOIN item ON item.id = item_fts.rowid WHERE item_fts MATCH ? ORDER BY rank`,
avec `?` = mots de l'utilisateur échappés (`'"' + mot.replace('"', '""') + '"*'` joints par des espaces).

### Temps réel

Choisir le plus simple qui suffit :

| Besoin | Outil | Exemples |
|---|---|---|
| Voir des changements à quelques secondes près | **polling HTMX** : `hx-trigger="every 5s"` sur le bloc (2 s si ça doit paraître instantané, 30-60 s pour un tableau de bord) | votes, statut d'une commande, liste partagée |
| Le serveur pousse un flux vers la page | **SSE** : `StreamingResponse(generator(), media_type="text/event-stream")` qui émet `event: maj\ndata: <html>\n\n` ; extension htmx SSE (îlot vendor `htmx-ext-sse`) | progression d'une tâche, fil d'activité, notifications dans la page |
| Échanges dans les deux sens, faible latence | **WebSocket** : `@app.websocket("/ws/…")` de FastAPI (uvicorn[standard] inclut le support) ; côté page un composant Alpine avec `WebSocket` natif, ou l'extension htmx ws (îlot vendor `htmx-ext-ws`) | chat, présence, jeu, édition à plusieurs |

Préférer le polling tant que l'enjeu n'est pas réellement temps réel : il ne demande rien de plus que des routes
ordinaires, se teste comme elles et survit aux redéploiements. Avec SSE ou WebSocket, à savoir :
- le verrou par code s'applique aussi : le middleware HTTP ne voit pas les WebSocket, donc la route vérifie
  elle-même le cookie `acces` (`websocket.cookies`) avant `accept()`, sinon `close(code=4401)` ; la CSP (`connect-src 'self'`
  couvre `wss://` sur le même domaine) ; Caddy relaie SSE et WebSocket sans configuration ;
- un redéploiement coupe les connexions : le client se reconnecte (l'extension htmx le fait ; avec `WebSocket`
  natif, reconnexion avec délai croissant dans le composant) et recharge l'état depuis une route normale ;
- l'état partagé vit dans SQLite, pas en mémoire : pendant une bascule, deux instances tournent ; une liste des
  connexions ouvertes en mémoire du processus suffit pour diffuser, tant que chaque message est aussi écrit en base ;
- tests : `TestClient(app).websocket_connect("/ws/…")` pour le nominal et le refus sans cookie.

### Tâches planifiées

Sous-commande dans `app/cli.py` (`uv run <p> rappel`) + entrée `[[timer]]` dans `stack.toml` (stack-deploy crée
le timer systemd). La tâche doit être idempotente (relançable sans effet double) et testée comme une fonction.

### Alertes depuis l'application

Pour te prévenir toi (pas les utilisateurs) : POST JSON vers ntfy avec `<P>_NTFY_TOPIC` défini dans
`/home/<p>/env` (même format que stack-notify, voir ops). Pour les utilisateurs : web push (pwa-push) ou push
natives (mobile).

### Journaux

`logging` standard vers stdout (journald) : `log = logging.getLogger(__name__)`. Pas de fichier de log, pas de
donnée personnelle (e-mail, IP) dans les messages. Lecture : `journalctl -u '<p>@*' -f`.

## 9. Frontend : gabarits, HTMX, Alpine CSP, CSS pur, design

### Gabarits

- `base.html` fixe l'ordre du `<head>` : viewport → titre → description → theme-color → config htmx → manifest
  → icônes → préchargement de la police → `app.css` → htmx → `{% block vendor %}` (îlots de la page) → `app.js`
  → Alpine CSP. Tous les scripts en `defer`, tous servis par `static()` (empreinte + cache 1 an).
- Un écran = `templates/<écran>.html` qui étend `base.html`. Un bloc rechargé par HTMX = `partials/_<bloc>.html`,
  **inclus** par la page (`{% include %}`) et rendu seul par la route `/partials/…` : un seul gabarit, deux usages.
- Macros (`macros.html`) pour ce qui se répète ≥ 3 fois : champ, bouton, icône, état vide.
- Pas de logique dans les gabarits au-delà d'un `if`/`for` : calculer dans la route ou une fonction.

### HTMX (n'inventer aucun autre motif)

| Cas | Attributs |
|---|---|
| Onglets / navigation partielle | `hx-get="/partials/x" hx-target="#panel" hx-push-url="/page?tab=x"` |
| Rafraîchissement auto | `hx-get="/partials/x" hx-trigger="every 5s" hx-target="this" hx-swap="outerHTML"` |
| Recherche | `hx-get="/partials/resultats" hx-trigger="input changed delay:300ms, search" hx-target="#resultats"` |
| Action sur un élément | `hx-post="/items/3/done" hx-target="closest li" hx-swap="outerHTML"` |
| Formulaire avec erreurs | `<form hx-post="/items" hx-target="this" hx-swap="outerHTML">` (le serveur renvoie le formulaire) |
| Suppression | `hx-delete="/items/3" hx-confirm="Supprimer ?" hx-target="closest li" hx-swap="delete"` |
| Voir plus | `hx-get="/partials/items?page=2" hx-target="#liste" hx-swap="beforeend"` sur le bouton, remplacé à chaque page |
| Chargement | `hx-indicator="#spin"` + `.htmx-indicator` (déjà dans app.css) ; `hx-disabled-elt="find button"` |
| Mise à jour croisée | réponse avec `HX-Trigger: liste-maj` ; bloc avec `hx-trigger="liste-maj from:body"` |

Sous CSP stricte (`<meta name="htmx-config">` dans base.html) : `allowEval: false` → **pas de `hx-on`, pas de
`hx-vals` avec `js:`**, pas de `hx-trigger` avec filtre `[…]` en JS. Tout comportement sort dans `app.js`.

### Alpine, build CSP

Le build CSP n'évalue pas de code arbitraire : les attributs ne contiennent que des noms de propriétés, de
méthodes ou des expressions simples. Toute logique vit dans un composant nommé de `app/static/js/app.js` :

```js
document.addEventListener("alpine:init", () => {
  Alpine.data("menu", () => ({
    open: false,
    toggle() { this.open = !this.open; },
    close() { this.open = false; },
    get label() { return this.open ? "Fermer" : "Menu"; },
  }));
});
```
```html
<nav x-data="menu" x-on:keydown.escape.window="close">
  <button x-on:click="toggle" x-text="label" x-bind:aria-expanded="open"></button>
  <ul x-show="open" x-cloak>…</ul>
</nav>
```
- Une classe conditionnelle : un getter qui renvoie la chaîne (`get classes() { return this.open ? "is-open" : "" }`).
- Partage : `x-on:toast.window="show"` + `window.dispatchEvent(new CustomEvent("toast", { detail: "…" }))`.
- Alpine pour l'état **local** (menu, popup, aperçu) ; HTMX pour tout ce qui vient du serveur. JS natif dans
  app.js (fonction nommée) pour les gestes ou calculs lourds. Au-delà de ~400 lignes : `static/js/<zone>.js`,
  chargé par les pages concernées via `{% block vendor %}`.

### CSS pur

Un fichier `app/static/css/app.css` organisé en couches : `@layer reset, tokens, base, layout, components, utilities;`

- **Tokens** (`@layer tokens`, `:root`) : seules définitions de couleurs (`--color-*`), polices (`--font-*`), tailles
  de texte (`--step-*`), espacements (`--space-*`), rayon (`--radius`), cible tactile (`--tap: 44px`), easing. Une
  valeur en dur ailleurs est une erreur (sauf 0, 1px de bordure, 50%).
- **Layout** : `.page` (largeur max + marges), `.stack-s|m|l` (espacement vertical), `.cluster` (ligne qui passe à la
  ligne), `.grid-auto` (grille responsive), `.center`. Construire les écrans avec eux avant d'écrire du CSS.
- **Composants** : une classe par composant (`.card`, `.btn`, `.field`), sous-parties en `.card-title`, variantes en
  `.btn-primary`, états en `.is-active` ou attributs ARIA (`[aria-expanded="true"]`). Imbrication native permise
  sur un niveau (`.card { & .card-title {…} }`).
- **Utilitaires** : peu, nommés par leur effet (`.muted`, `.small`, `.tabular`, `.visually-hidden`).
- Mobile d'abord : styles de base pour 390 px, puis `@media (min-width: 48rem)` et `(min-width: 72rem)`.
- Mode sombre seulement si demandé : `color-scheme: light dark` + `light-dark()` dans les tokens.
- Animations : `transition`/`@keyframes` dans app.css, toujours neutralisées par `prefers-reduced-motion`.
- Pas de `!important` (sauf la règle de mouvement réduit). Au-delà de ~400 lignes : `css/tokens.css`,
  `css/components.css`… chargés dans l'ordre des couches par base.html.

### États obligatoires de chaque écran

- **Vide** : `.empty` avec une phrase utile et l'action pour commencer.
- **Chargement** : indicateur HTMX sur le déclencheur ; jamais d'écran figé sans retour.
- **Erreur** : toast (texte court renvoyé par le serveur) ; formulaire re-rendu avec le message sous le champ.
- **Succès** : contenu mis à jour + toast discret si l'action n'est pas visible.

### Accessibilité (vérifiée sur les captures)

`lang="fr"` ; chaque champ a un `<label>` ; focus visible (`:focus-visible`) ; cibles ≥ 44 px ; contraste du texte
≥ 4,5:1 ; `aria-live` pour les messages (le toast l'a) ; boutons = `<button>`, liens = `<a href>` ; icônes seules
avec `aria-label` ; champs à 16 px minimum (sinon zoom iOS).

### Design

1. Partir du brief de la fiche projet (3 adjectifs + 1 référence).
2. Écrire les tokens (couleurs, typographie, espacements), puis les composants, puis **un écran de référence**.
3. `uv run shot` et regarder : hiérarchie, alignements, marges, états. Corriger avant d'écrire les autres écrans.
4. Police : Inter (vendorisée) par défaut ; une autre police libre (OFL) s'ajoute à vendor.toml (paquet
   `@fontsource-variable/<nom>`).
5. Icônes : SVG inline via une macro, `stroke="currentColor"`, ou fichiers dans `static/icons/`.
6. Images : WebP, `width`/`height` renseignés, `loading="lazy"` sous la ligne de flottaison.

## 10. Libs JS : la règle des îlots

La stack n'a pas de build, mais certains besoins méritent une lib éprouvée (glisser-déposer, graphiques,
cartes). Une lib entre dans un projet comme un **îlot** : un fichier figé, enveloppé dans un seul composant.

### Avant d'ajouter une lib : le natif d'abord

| Besoin | Natif |
|---|---|
| Fenêtre modale | `<dialog>` + `showModal()` |
| Menu, info-bulle | attribut `popover` |
| Accordéon | `<details>` / `<summary>` |
| Date, heure, couleur | `<input type="date|time|color">` |
| Transitions entre pages | View Transitions (`@view-transition { navigation: auto; }`) |
| Positionner un menu | CSS anchor positioning (avec repli simple) |
| Graphique simple | SVG rendu par le serveur dans le gabarit (barres, lignes, jauges) |

### Conditions pour une lib

1. **Un fichier** (UMD qui pose une globale, ou ESM sans import externe), **sans dépendances**.
2. Version exacte + sha256 de l'archive dans `vendor.toml` ; `uv run vendor` l'installe et met à jour
   `vendor.lock` ; `test_rules.py` vérifie que rien n'a été modifié à la main.
3. Enveloppée dans **un seul composant Alpine** (ou une fonction nommée) dans `app.js` ou `static/js/<zone>.js`.
4. Chargée seulement par les pages qui l'utilisent : `{% block vendor %}<script src="{{ static('vendor/x.min.js') }}" defer></script>{% endblock %}`.
5. Poids raisonnable (≲ 60 ko compressés, sauf fonctionnalité très graphique : plus bas) ; une ligne dans `COLLABORATION.md` (date, lib, pourquoi, alternative native écartée).
6. Pas d'*import map* (script inline, bloqué par la CSP) : un module importe la lib par son chemin absolu
   (`import Sortable from "/static/vendor/sortable.esm.js"`) ou on utilise la globale UMD.

### Ajouter une entrée

```bash
uv run vendor --sha https://registry.npmjs.org/sortablejs/-/sortablejs-1.15.7.tgz   # → sha256
```
```toml
[sortable]
version = "1.15.7"
url = "https://registry.npmjs.org/sortablejs/-/sortablejs-1.15.7.tgz"
sha256 = "66cbfc8fa18860783584fe0c346baf6cbf3399da72d23d21053425ba232abed4"
extract = "package/Sortable.min.js"      # fichier ou dossier dans l'archive (préfixe package/)
to = "app/static/vendor/sortable.min.js"
```
Puis `uv run vendor`. Mettre à jour : changer version, url et sha256, relancer.

### Liste validée (versions vérifiées le 4 décembre 2026)

| Lib | Usage | Entrée (`extract` → `to`) | sha256 de l'archive |
|---|---|---|---|
| htmx 2.0.11 | (de base) | `package/dist/htmx.min.js` | `165a2655073e9e6e55e307a7c74e8ebcdb76afb7701f9c16cfd106a13add408e` |
| @alpinejs/csp 3.17.6 | (de base) | `package/dist/cdn.min.js` | `b15aa0c44fef72a1caa3e796c76d57055399b04bd7b50003ed3aa1bfd9937f2b` |
| sortablejs 1.15.7 | glisser-déposer, tri de listes | `package/Sortable.min.js` | `66cbfc8fa18860783584fe0c346baf6cbf3399da72d23d21053425ba232abed4` |
| uplot 1.6.32 | séries temporelles, graphiques denses | `package/dist/uPlot.iife.min.js` + `package/dist/uPlot.min.css` | `4b8a8191e425658e3ea8c8c1314b0fc679c861ee3a1af2b20c7b16ba50b5133d` |
| htmx-ext-sse 2.2.4 | temps réel (SSE) | `package/dist/sse.min.js` | `90b46f5ab915ba2f64e6348448c8dba509277a47e15c125ffb65754eb4f6b5dc` |
| htmx-ext-ws 2.0.4 | temps réel (WebSocket) | `package/dist/ws.min.js` | `bbaf50dad41c4acefeb7c7ffdb1c961f7c64ea1d0258a5f7f86948dbfb4d2f25` |
| three 0.187.0 | 3D (WebGL) ; deux entrées `three` et `three-core` | `package/build/three.module.js` et `package/build/three.core.js` → `app/static/vendor/three/` | `ff540832ded0cfe919764d24a3d88f3e2a05f23303f876423e4f893841e90728` |
| @ionic/core 9.0.15 | composants natifs (app mobile) | dossier `package/dist/ionic` + `package/css/ionic.bundle.css` | `260dc94f5ff45d049d8e3f1ef7a2bd924803b1aa3dc96756c241299f0d86337f` |

URL d'archive npm : `https://registry.npmjs.org/<paquet>/-/<nom>-<version>.tgz` (pour un paquet `@scope/nom` :
`https://registry.npmjs.org/@scope/nom/-/nom-<version>.tgz`).

### Exemple : liste triable (SortableJS + HTMX)

```html
{% block vendor %}<script src="{{ static('vendor/sortable.min.js') }}" defer></script>{% endblock %}
<ul x-data="sortable" data-url="/items/ordre" id="items">
  {% for item in items %}<li data-id="{{ item.id }}">{{ item.name }}</li>{% endfor %}
</ul>
```
```js
Alpine.data("sortable", () => ({
  init() {
    Sortable.create(this.$el, {
      animation: 150,
      onEnd: () => {
        const ids = [...this.$el.children].map((li) => li.dataset.id);
        htmx.ajax("POST", this.$el.dataset.url, { values: { ids: ids.join(",") }, swap: "none" });
      },
    });
  },
}));
```
Route : `POST /items/ordre` avec `ids: str = Form("")`, met à jour une colonne `position` dans une transaction.

### Fonctionnalité très graphique : simulation, 3D, animation

Quand le cœur du projet est une scène (simulation de gravité, vue 3D, animation trouvée sur un CodePen), la scène
peut sortir des limites ci-dessus : du JS natif aussi long qu'il faut (découpé en modules), une lib plus lourde que
60 ko, three.js. Une condition : que ce soit soigné (fluide, net, responsive, mouvement réduit respecté) et noté
dans `COLLABORATION.md` (quoi, pourquoi, poids).

**Tout ce qui l'entoure ne change pas** : pages FastAPI et gabarits, HTMX pour les échanges, Alpine pour les
contrôles, CSS pur, SQLite, CSP, pas de build, pas de CDN (la lib du CodePen passe par `vendor.toml`, depuis le
registre npm), déploiement. La scène est un îlot plus gros, pas une seconde application.

**Organisation**
- Un `<canvas>` dans le gabarit, avec `role="img"` et un `aria-label` qui décrit la scène ; les contrôles sont de
  vrais éléments HTML (boutons, `<input type="range">`), utilisables au clavier.
- Un dossier `app/static/js/<scène>/` : `physique.js` (état et calcul, sans DOM), `rendu.js` (dessin),
  `scene.js` (boucle, entrées, taille). Imports relatifs entre eux (`import { pas } from "./physique.js"`), chargé
  par `{% block vendor %}<script type="module" src="{{ static('js/<scène>/scene.js') }}"></script>{% endblock %}`.
- `// @ts-check` et des annotations JSDoc en tête de chaque module : l'éditeur vérifie les types, sans build.
- La scène expose quelques fonctions (`demarrer`, `arreter`, `regler(nom, valeur)`) ; un composant Alpine les
  appelle depuis les contrôles. Dans l'autre sens, la scène émet un `CustomEvent` (ex. `orbite:collision`) pour ce
  qui s'affiche hors du canvas. La boucle n'appelle jamais Alpine et l'état de la scène n'est pas réactif (un objet
  simple, pas un `Alpine.reactive` modifié 60 fois par seconde).
- Sauvegarder (scénario, paramètres, score) : un JSON envoyé par `htmx.ajax` ou un formulaire, validé côté serveur,
  rangé dans SQLite, comme le reste.

**Boucle et calcul**
- `requestAnimationFrame` pour le rendu ; la physique avance par pas fixes (accumulateur, ex. 1/120 s), pour que le
  résultat ne dépende pas de la fréquence de l'écran. Pas de plus de ~5 pas par image (sinon l'onglet gèle après
  une pause).
- Orbites et gravité : un intégrateur symplectique (leapfrog / Verlet vitesse) ; Euler explicite fait dériver
  l'énergie et les orbites spiralent. Adoucir la force à courte distance (`r² + ε²`) contre les explosions.
- Netteté : taille du canvas × `devicePixelRatio`, recalculée par un `ResizeObserver`.
- Pause quand l'onglet est caché (`visibilitychange`) ou la scène hors de l'écran (`IntersectionObserver`).
- `prefers-reduced-motion` : la scène démarre en pause, avec un bouton lecture visible.
- Beaucoup de calcul (milliers de corps) : un Web Worker (`worker-src 'self'` est déjà permis) qui renvoie un
  `Float32Array` transféré par `postMessage`.

**Tests** : la physique, sans DOM, se teste dans un vrai navigateur avec Playwright (déjà installé). Un fichier
`tests/test_navigateur_<scène>.py` : le workflow commun installe Chromium seulement si un tel fichier existe.
```python
from playwright.sync_api import sync_playwright
from app.tasks import _browser, _server

def test_energie_conservee():
    with _server() as url, sync_playwright() as p:
        page = _browser(p).new_page()
        page.goto(url + "/healthz")  # même origine que /static
        derive = page.evaluate("""async () => {
            const m = await import("/static/js/orbite/physique.js");
            const s = m.systemeSoleilTerre(); const e0 = m.energie(s);
            for (let i = 0; i < 10000; i++) m.pas(s, 1 / 120);
            return Math.abs(m.energie(s) - e0) / Math.abs(e0);
        }""")
        assert derive < 1e-3
```
Dans ces tests : `page.evaluate` et les sélecteurs (`wait_for_selector`), pas `wait_for_function("…")` avec une
chaîne (évaluée dans la page, donc bloquée par la CSP).

**three.js** : toléré, malgré son poids (~420 ko compressés). Les modules annexes (`OrbitControls`…) importent
`"three"` par son nom, ce qui exige une *import map* : c'est le seul script inline permis, autorisé par son
empreinte dans la CSP.
```toml
[three]
version = "0.187.0"
url = "https://registry.npmjs.org/three/-/three-0.187.0.tgz"
sha256 = "ff540832ded0cfe919764d24a3d88f3e2a05f23303f876423e4f893841e90728"
extract = "package/build/three.module.js"
to = "app/static/vendor/three/three.module.js"

[three-core]      # même archive ; three.module.js l'importe par ./three.core.js
version = "0.187.0"
url = "https://registry.npmjs.org/three/-/three-0.187.0.tgz"
sha256 = "ff540832ded0cfe919764d24a3d88f3e2a05f23303f876423e4f893841e90728"
extract = "package/build/three.core.js"
to = "app/static/vendor/three/three.core.js"

[three-orbitcontrols]   # une entrée par module annexe utilisé
version = "0.187.0"
url = "https://registry.npmjs.org/three/-/three-0.187.0.tgz"
sha256 = "ff540832ded0cfe919764d24a3d88f3e2a05f23303f876423e4f893841e90728"
extract = "package/examples/jsm/controls/OrbitControls.js"
to = "app/static/vendor/three/addons/controls/OrbitControls.js"
```
```python
# app/web.py : l'import map, exposée aux gabarits
IMPORTMAP = json.dumps({"imports": {
    "three": "/static/vendor/three/three.module.js",
    "three/addons/": "/static/vendor/three/addons/",
}})
templates.env.globals.update(importmap=IMPORTMAP)

# app/main.py : son empreinte autorisée dans script-src
digest = base64.b64encode(hashlib.sha256(IMPORTMAP.encode()).digest()).decode()
"script-src 'self' 'sha256-" + digest + "'",
```
```html
{% block vendor %}
<script type="importmap">{{ importmap|safe }}</script>  {# avant tout module #}
<script type="module" src="{{ static('js/galaxie/scene.js') }}"></script>
{% endblock %}
```
Dans les modules : `import * as THREE from "three"` et
`import { OrbitControls } from "three/addons/controls/OrbitControls.js"`. Bonnes pratiques propres à three.js :
`renderer.setPixelRatio(Math.min(devicePixelRatio, 2))`, `renderer.setAnimationLoop` (arrêté hors écran),
`dispose()` des géométries, matériaux et textures quand la scène est retirée (navigation HTMX), une seule
`WebGLRenderer` par page.

## 11. PWA et notifications web push

### PWA (déjà dans le modèle)

- `/manifest.webmanifest` (route dans main.py, nom = `config.TITLE`), icônes générées par `uv run icons` depuis
  `app/static/icons/icon.svg` (dessin carré, centré ; la version « maskable » a une marge de sécurité).
- `/sw.js` servi à la racine (portée = tout le site), `Cache-Control: no-cache`. Il ne met en cache que les
  fichiers statiques versionnés (`/static/…?v=`) ; les pages passent toujours par le réseau (pas de mode hors
  ligne par défaut : à décider explicitement, avec une page `/hors-ligne`).
- Changer le comportement du SW : incrémenter `CACHE` dans sw.js.
- **Encart d'installation** (si la fiche le demande) : composant Alpine `install` qui montre, selon l'appareil,
  le bouton natif (`beforeinstallprompt`, Android/Chrome) ou l'instruction iOS (« Partager → Sur l'écran
  d'accueil ») ; masqué si `matchMedia("(display-mode: standalone)")` ou après un refus (localStorage).

### Notifications web push

Dépendance `pywebpush` (à ajouter avec `uv add pywebpush`, noté dans COLLABORATION.md).

**Limites à connaître** : sur iPhone/iPad, uniquement si la PWA est **installée sur l'écran d'accueil**
(iOS 16.4+) ; la permission doit être demandée **depuis un geste** (clic) ; jamais au chargement. HTTPS
obligatoire (localhost accepté en dev). Dans l'app Capacitor, utiliser les push natives (§12 Mobile).

**Clés VAPID**, créées au premier `init` et stockées dans `settings` :
```python
import base64
from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid01  # installé avec pywebpush


def ensure_vapid(conn):
    if db.setting(conn, "vapid_private"):
        return
    v = Vapid01()
    v.generate_keys()
    raw = v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    db.set_setting(conn, "vapid_private", v.private_pem().decode())
    db.set_setting(conn, "vapid_public", base64.urlsafe_b64encode(raw).rstrip(b"=").decode())
```

**Table** :
```sql
CREATE TABLE IF NOT EXISTS push_subscription (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES user(id) ON DELETE CASCADE,
    endpoint TEXT NOT NULL UNIQUE, p256dh TEXT NOT NULL, auth TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

**Routes** (`app/routes/api.py`, JSON) : `GET /api/push/key` → `{"key": vapid_public}` ; `POST /api/push/subscribe`
(corps = `PushSubscription.toJSON()`, upsert par endpoint) ; `POST /api/push/unsubscribe`.

**Composant** (app.js) :
```js
Alpine.data("push", () => ({
  state: "inconnu",  // inconnu | actif | refuse | indisponible
  async init() {
    if (!("PushManager" in window)) return (this.state = "indisponible");
    const reg = await navigator.serviceWorker.ready;
    this.state = (await reg.pushManager.getSubscription()) ? "actif" : Notification.permission === "denied" ? "refuse" : "inconnu";
  },
  async enable() {  // x-on:click="enable" : depuis un geste
    const { key } = await (await fetch("/api/push/key")).json();
    const reg = await navigator.serviceWorker.ready;
    const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64ToBytes(key) });
    await fetch("/api/push/subscribe", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(sub) });
    this.state = "actif";
  },
}));
const b64ToBytes = (s) => Uint8Array.from(atob((s + "=".repeat((4 - (s.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
```

**Envoi** (`app/push.py`) :
```python
import json
from pywebpush import WebPushException, webpush


def send(conn, user_id, title, body, url="/"):
    private = db.setting(conn, "vapid_private")
    for s in conn.execute("SELECT * FROM push_subscription WHERE user_id = ?", (user_id,)).fetchall():
        info = {"endpoint": s["endpoint"], "keys": {"p256dh": s["p256dh"], "auth": s["auth"]}}
        try:
            webpush(
                info,
                json.dumps({"title": title, "body": body, "url": url}),
                vapid_private_key=private,
                vapid_claims={"sub": f"mailto:{ADMIN_EMAIL}"},
                timeout=10,
            )
        except WebPushException as e:
            if e.response is not None and e.response.status_code in (404, 410):  # abonnement expiré
                conn.execute("DELETE FROM push_subscription WHERE id = ?", (s["id"],))
```
Le service worker du modèle affiche déjà la notification (`push`) et ouvre l'URL au clic (`notificationclick`).
Envois planifiés : sous-commande CLI + timer dans stack.toml. Tests : `monkeypatch` de `webpush`.

**Tester sur téléphone** : la prod, ou un tunnel HTTPS vers `uv run dev` (Tailscale Serve, `cloudflared tunnel
--url http://localhost:8000`).

## 12. Application iOS / Android : Capacitor + Ionic core

### Principe

L'app native est une **coquille Capacitor qui charge le site en ligne** (`server.url = https://<domaine>`).
Le web reste sans build et se met à jour à chaque `git push`, sans repasser par l'App Store. Les écrans de l'app
utilisent les **composants Ionic** (vendorisés, servis par le site) pour un rendu et des gestes natifs, et les
**plugins Capacitor** pour ce que le web ne fait pas (push natives, retour haptique, partage, barre d'état).

Le seul build de la stack vit dans `mobile/` : npm, Capacitor, Xcode/Android Studio. Il ne contient **aucun code
web** (seulement la config, les icônes, une page hors ligne). Le garde-fou n'autorise npm que dans `mobile/`.

Prérequis : un Mac avec Xcode à jour (iOS), un compte Apple Developer (99 €/an), Android Studio (Android).

### Mise en place (une fois par projet)

```
mobile/
  package.json            ← @capacitor/core, cli, ios, android, plugins (versions exactes)
  capacitor.config.json
  www/index.html          ← page de secours minimale (webDir obligatoire)
  www/hors-ligne.html     ← affichée si le site est injoignable
  assets/icon.png  assets/splash.png   ← sources pour @capacitor/assets
  ios/  android/          ← générés par `npx cap add`, commités (réglages Xcode, Info.plist, entitlements)
```

`capacitor.config.json` :
```json
{
  "appId": "fr.ebgn.<p>",
  "appName": "<Titre>",
  "webDir": "www",
  "appendUserAgent": "ebgn-app",
  "server": { "url": "https://<p>.ebgn.fr", "cleartext": false, "errorPath": "hors-ligne.html" },
  "ios": { "contentInset": "never", "limitsNavigationsToAppBoundDomains": false },
  "plugins": { "PushNotifications": { "presentationOptions": ["badge", "sound", "alert"] } }
}
```

Commandes (toujours depuis `mobile/`) :
```
cd mobile && npm install --save-exact @capacitor/core@9 @capacitor/ios@9 @capacitor/android@9 \
  @capacitor/push-notifications @capacitor/haptics @capacitor/share @capacitor/status-bar \
  @capacitor/splash-screen @capacitor/app && npm install --save-exact -D @capacitor/cli@9 @capacitor/assets
cd mobile && npx cap add ios && npx cap add android
cd mobile && npx @capacitor/assets generate          # icônes et écrans de lancement
cd mobile && npx cap sync && npx cap open ios         # puis Product → Archive dans Xcode
```
Le workflow de déploiement exclut `mobile/` de l'envoi au VPS. `.gitignore` exclut `node_modules`, Pods, `.gradle`.

### Côté web : détecter l'app, charger Ionic

- L'app ajoute `ebgn-app` au User-Agent : `request.state.app = "ebgn-app" in request.headers.get("user-agent", "")`
  (middleware), et un gabarit `base_app.html` (ou des blocs conditionnels) pour la navigation native.
- Ionic core vendorisé (§10 Libs JS) : deux entrées, le dossier `package/dist/ionic` → `app/static/vendor/ionic/`
  et `package/css/ionic.bundle.css` → `app/static/vendor/ionic.bundle.css`. Chargement :
  `<script type="module" src="/static/vendor/ionic/ionic.esm.js"></script>` (chemin fixe : Ionic charge ses
  morceaux à côté de ce fichier) + la feuille de style.
- **CSP** : les composants Ionic injectent leurs styles dans leur shadow DOM. Pour un projet qui utilise Ionic,
  `style-src 'self' 'unsafe-inline'` (décision à noter dans COLLABORATION.md) ; `script-src` reste `'self'`.
- Thème : relier les tokens aux variables Ionic dans app.css (`--ion-color-primary: var(--color-accent);`,
  `--ion-font-family: var(--font-sans);`, `--ion-background-color: var(--color-paper);`).
- Composants Ionic utiles : `ion-tabs`/`ion-tab-bar` (navigation), `ion-header`/`ion-toolbar`, `ion-list`/`ion-item`,
  `ion-toggle`, `ion-action-sheet`, `ion-refresher` (tirer pour rafraîchir → `htmx.trigger`), `ion-modal`. HTMX et
  Alpine fonctionnent dessus comme sur du HTML ordinaire ; écouter les événements Ionic (`ionChange`) dans app.js.
- Plugins depuis le web, sans import (le pont Capacitor est injecté dans la page) :
```js
const native = window.Capacitor?.isNativePlatform?.() ?? false;
const { Haptics, Share, PushNotifications } = window.Capacitor?.Plugins ?? {};
if (native) Haptics.impact({ style: "LIGHT" });
```

### Notifications natives

Inscription (app.js, seulement si `native`) : `PushNotifications.requestPermissions()` puis `register()` ;
l'événement `registration` donne le jeton de l'appareil → `POST /api/push/device {token, platform}` (table
`device(token UNIQUE, platform, user_id, created_at)`). Sur iOS, le jeton est un jeton **APNs**.

Envoi iOS (APNs, authentification par clé `.p8`) — dépendances `httpx[http2]` et `pyjwt[crypto]` :
```python
token = jwt.encode({"iss": TEAM_ID, "iat": int(time.time())}, P8_KEY, algorithm="ES256", headers={"kid": KEY_ID})
# réutiliser le même JWT 20 à 50 minutes (Apple refuse un renouvellement plus fréquent que toutes les 20 min)
httpx.Client(http2=True).post(
    f"https://api.push.apple.com/3/device/{device_token}",  # api.sandbox.push.apple.com pour les builds Xcode de dev
    headers={
        "authorization": f"bearer {token}",
        "apns-topic": APP_ID,
        "apns-push-type": "alert",
        "apns-priority": "10",
    },
    json={"aps": {"alert": {"title": title, "body": body}, "sound": "default"}, "url": url},
)  # 410 → supprimer l'appareil
```
Secrets `APNS_TEAM_ID`, `APNS_KEY_ID`, `APNS_KEY` (contenu du .p8) dans `/home/<p>/env`. Android : Firebase Cloud
Messaging (API HTTP v1, compte de service) seulement quand une version Android est publiée.

### Passer la revue de l'App Store (à cocher avant chaque soumission)

```
[ ] 4.2 « fonctionnalité minimale » : navigation native Ionic (tab bar, en-têtes), push natives, retour haptique,
    partage natif, page hors ligne — pas un simple site dans un cadre
[ ] 5.1.1(v) suppression du compte depuis l'app si l'app crée des comptes
[ ] 4.8 « Se connecter avec Apple » proposé si une connexion tierce (Google…) existe
[ ] Manifeste de confidentialité (PrivacyInfo.xcprivacy) et fiche « confidentialité » d'App Store Connect remplis
[ ] Aucun lien vers un paiement externe pour du contenu numérique (règle 3.1.1)
[ ] Compte de démonstration fourni aux examinateurs si l'app demande une connexion
[ ] Icônes, écran de lancement, captures 6,9" et 13" ; numéro de version et de build incrémentés
[ ] Liens universels si nécessaires : /.well-known/apple-app-site-association servi par l'app (JSON)
```

Le contenu web peut évoluer sans nouvelle soumission tant que la fonction principale de l'app reste la même ;
toute nouvelle permission ou fonction native demande une nouvelle version.

### Publier

iOS : Xcode → Archive → Distribute → App Store Connect → TestFlight (tests) → soumission. Android :
`npx cap open android` → Build → Generate Signed Bundle → Play Console. Pas de CI mobile par défaut (macOS
requis) ; à ajouter seulement si les sorties deviennent fréquentes.

## 13. Déploiement

### Vue d'ensemble

```
git push (branche par défaut)
  → GitHub Actions : workflow commun friponetgalopin/boilerplate/.github/workflows/deploy-commun.yml@main
      1. uv sync --frozen && uv run check
      2. rsync du code → VPS:/srv/stack/incoming/<p>/
      3. ssh VPS stack-deploy <p> <sha>
  → stack-deploy (VPS, root) : utilisateur, code, uv sync, init de la base, ports, systemd, timers, Caddy,
    redémarrage d'une instance puis de l'autre (vérifie /healthz), alerte ntfy si échec
```
Autres branches : tests seulement. Redéployer sans commit : onglet Actions → deploy → Run workflow.

### Dans un projet

- `.github/workflows/deploy.yml` (quelques lignes, ne pas modifier) : `uses: friponetgalopin/boilerplate/.github/workflows/deploy-commun.yml@main`
  + `secrets: inherit`.
- `stack.toml` (optionnel) :
```toml
[site]
domain = "ebgn.fr"              # défaut : <p>.<STACK_DOMAIN> (couvert par le DNS joker, rien à faire)
aliases = ["www.autre.fr"]      # domaines supplémentaires : un enregistrement A vers le VPS chacun
public = true                   # false : outil interne (robots Disallow + noindex)

[[timer]]
name = "rappel"
on = "Mon..Fri *-*-* 11:30:00"  # OnCalendar systemd, heure de Paris
run = "notify first"            # → uv run <p> notify first, en tant qu'utilisateur <p>
```
- Le domaine nu (ex. `ebgn.fr`) reçoit automatiquement la redirection `www.` → domaine nu.

### Ce que stack-deploy crée sur le VPS

| Élément | Emplacement |
|---|---|
| Utilisateur | `<p>` (shell nologin), home `/home/<p>` (750) |
| Code | `/home/<p>/app` (remplacé à chaque déploiement, `REVISION` = sha) |
| Données | `/home/<p>/data` (jamais touché ; SQLite, uploads, `drain-<port>` pendant les bascules) |
| Secrets applicatifs | `/home/<p>/env` (root:<p>, 640), lignes `<P>_CLE=valeur`, créé vide |
| Ports | 2 ports consécutifs (`PORT`, `PORT+1`) attribués une fois, registre `/etc/stack/ports` |
| Services | `<p>@<PORT>.service`, `<p>@<PORT+1>.service` (modèle `/etc/systemd/system/<p>@.service`) |
| Timers | `<p>-<nom>.timer` / `.service`, retirés s'ils disparaissent de stack.toml |
| Site | `/etc/caddy/sites/<p>.caddy` : HTTPS auto, gzip/zstd, 2 instances, logs JSON `/var/log/caddy/<p>.access.log` (7 jours) |

Variables posées dans l'unité : `<P>_DATA_DIR`, `<P>_PORT`, `<P>_BASE_URL=https://<domaine>`, `<P>_PUBLIC`.

### Secrets

**Organisation GitHub `friponetgalopin`** (Settings → Secrets and variables → Actions, accès « public repositories ») :

| Secret | Usage |
|---|---|
| `VPS_HOST` | IP du VPS (obligatoire) |
| `VPS_SSH_KEY` | clé privée SSH root dédiée au déploiement, complète, lignes BEGIN/END comprises (obligatoire) |
| `NTFY_TOPIC`, `NTFY_URL` | alertes téléphone (voir ops) |
| `ALERT_EMAIL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | alertes e-mail |
| `RESTIC_REPOSITORY`, `RESTIC_PASSWORD`, `RESTIC_AWS_ACCESS_KEY_ID`, `RESTIC_AWS_SECRET_ACCESS_KEY` | sauvegardes |

Offre gratuite : les secrets d'organisation ne sont lus que par les **dépôts publics**. Un dépôt privé doit
recevoir `VPS_HOST` et `VPS_SSH_KEY` en secrets de dépôt (ou passer à l'offre Team). Les secrets d'une app
(SMTP, Stripe, APNs) ne passent jamais par GitHub : `/home/<p>/env` sur le VPS (en SSH, `nano`, puis
`systemctl restart '<p>@*'` ou un redéploiement).

Clé de déploiement (une fois) : `ssh-keygen -t ed25519 -f ~/.ssh/ebgn_deploy -N ""`, la `.pub` dans
`/root/.ssh/authorized_keys` du VPS, la privée dans `VPS_SSH_KEY`.

### Mettre à jour la stack pour tous les projets

Le workflow commun et les scripts VPS vivent dans `friponetgalopin/boilerplate`. Les projets appellent le
workflow commun **par `@main`** (choix fait pour ne rien avoir à penser : pas d'étiquette à déplacer) : un commit
sur `main` du boilerplate s'applique à tous les projets dès leur déploiement suivant. En contrepartie :
- toucher `deploy-commun.yml` sur une branche, et ne la fusionner dans `main` qu'une fois le workflow `test` vert ;
- rester compatible : ne pas renommer un secret ni changer ce que le workflow attend d'un projet sans mettre à
  jour tous les projets dans la foulée ;
- si un déploiement casse partout : `git revert` du dernier commit du boilerplate, puis relancer le déploiement.

Les scripts VPS sont réinstallés par le workflow `vps.yml` (automatique quand `infra/` change, ou Run workflow).

Dans un projet, `STACK.md`, le garde-fou et les fichiers de règles se mettent à jour avec
`python3 scripts/init_project.py --mettre-a-jour <chemin d'un clone du boilerplate>` (relire le diff, puis commit).

### Retour arrière

`git revert <sha>` + push (≈ 40 s). Les migrations étant additives, l'ancien code tourne sur la nouvelle base.
Le VPS ne garde pas d'historique du code (pas de `.git` envoyé) : un retour arrière passe toujours par un revert.

### Restaurer des données (restic)

```
systemctl stop '<p>@*'
restic snapshots --tag nightly                                     # (variables : source /etc/stack/secrets.env)
restic restore latest --tag nightly --target /tmp/restore --include /var/backups/stack/staging/<p>
rm -f /home/<p>/data/*.sqlite3-wal /home/<p>/data/*.sqlite3-shm
rsync -a /tmp/restore/var/backups/stack/staging/<p>/ /home/<p>/data/ && chown -R <p>: /home/<p>/data
systemctl start '<p>@*'
```

### Migrer un ancien projet (ebgn, iodej) vers ce déploiement

1. Transférer le dépôt dans l'organisation `friponetgalopin` (Settings → Transfer), le garder public.
2. Remplacer `.github/workflows/deploy.yml` par celle du boilerplate (sans la ligne `if:`) ; supprimer `scripts/install.sh`,
   `scripts/remote-deploy.sh` ; ajouter `stack.toml` (ebgn : `domain = "ebgn.fr"`).
3. Copier depuis le boilerplate : `STACK.md`, `CLAUDE.md`, `PITCH.md`, `TODO.md`, `COLLABORATION.md`, `REVIEW.md`,
   `scripts/init_project.py`, `.claude/`, `vendor.toml`, `app/vendoring.py`, `tests/test_rules.py` ; puis `uv run vendor`.
4. Inscrire l'ancien couple de ports pour éviter une bascule : `echo "iodej 8000" >> /etc/stack/ports` (ebgn : 8010).
   Données : déjà dans `/home/<p>/data` si le projet suivait l'ancien stack.md ; sinon les y déplacer service arrêté.
5. Retirer l'ancien site Caddy s'il a un autre nom, puis push. Anciens timers (ex. `iodej-notify-*`) : les
   déclarer dans stack.toml ; stack-deploy retire ceux qui manquent.
6. Tailwind → CSS pur : remplacer `input.css` et les classes utilitaires par les couches de app.css (à faire
   écran par écran, captures avant/après).

### Dépannage

| Symptôme | Cause et remède |
|---|---|
| `Secrets VPS_HOST / VPS_SSH_KEY absents` | dépôt privé, ou secrets d'organisation non partagés aux dépôts publics |
| `error in libcrypto` | clé collée sans ses lignes BEGIN/END |
| `port … occupé par un autre programme` | un ancien service (nginx, dev oublié) : l'arrêter, ou retirer la ligne du projet dans `/etc/stack/ports` |
| `<p>@<port> ne répond pas` | erreur au démarrage : `journalctl -u '<p>@*' -n 50` |
| Site en HTTP 502 | les deux instances sont arrêtées : `systemctl status '<p>@*'` |
| Certificat absent | DNS pas encore pointé vers le VPS (`dig +short <domaine>`), ou AAAA vers une autre machine |
| Page « domaine parqué » | enregistrement A encore chez l'hébergeur DNS |

## 14. VPS : couche globale, alertes, sauvegardes, trafic et surveillance

### La couche globale (dépôt friponetgalopin/boilerplate, dossier `infra/`)

Installée par `infra/bootstrap.sh`, lancé par le workflow `vps.yml` (automatiquement quand `infra/` change, ou
Run workflow depuis le téléphone). Idempotent. Il installe :

- paquets : curl, rsync, acl, restic, python3, sqlite3, mises à jour de sécurité automatiques ;
- **Caddy** (dépôt officiel), `/etc/caddy/Caddyfile` = `import sites/*.caddy`, logs dans `/var/log/caddy` ;
- **uv** global (`/usr/local/bin/uv`, mis à jour à chaque passage) ;
- `/etc/stack/stack.env` (`STACK_DOMAIN=ebgn.fr`, `PORT_MIN=8000`, `PORT_MAX=8990`, jamais écrasé),
  `/etc/stack/secrets.env` (600, rempli depuis les secrets de l'organisation), `/etc/stack/ports` (registre) ;
- `/usr/local/bin/stack-deploy`, `stack-notify`, `stack-backup` ; le timer `stack-backup.timer` (03:30).

Premier passage sur un VPS neuf (Ubuntu 24.04+) : la clé publique de déploiement dans
`/root/.ssh/authorized_keys`, DNS `@` et `*.ebgn.fr` vers l'IP, secrets `VPS_HOST`/`VPS_SSH_KEY` dans
l'organisation, puis Run workflow « vps ». Sécurité de base : connexion SSH par clé uniquement
(`PasswordAuthentication no`), ufw ouvert sur 22, 80, 443.

### Alertes : ntfy et e-mail

`stack-notify [-p low|default|high] [--email] "titre" "message"` :
- **ntfy** (notification sur le téléphone, app ntfy, abonnement au sujet `NTFY_TOPIC`) : ce qui demande d'agir
  vite — déploiement raté (high), site injoignable, disque > 90 %, déploiement réussi (low, silencieux).
- **e-mail en plus** (`--email`) : ce qui est grave ou à garder — sauvegarde ratée, déploiement raté.
- Sujet ntfy : long et aléatoire (`openssl rand -hex 16`), c'est le seul secret ; serveur `https://ntfy.sh` par
  défaut (`NTFY_URL` pour un serveur à soi).
- E-mail : n'importe quel SMTP transactionnel (`SMTP_*`, `ALERT_EMAIL`). Sans configuration, la commande ne fait
  rien et ne casse pas l'appelant.

Depuis une application (prévenir l'administrateur) : même JSON vers ntfy avec `<P>_NTFY_TOPIC` dans
`/home/<p>/env` ; les utilisateurs, eux, reçoivent des web push ou des push natives.

### Sauvegardes (restic, hors du VPS)

`stack-backup` chaque nuit : pour chaque projet du registre, copie cohérente des bases SQLite (API de sauvegarde
en ligne, sans arrêt) + autres fichiers de `data/`, puis `restic backup` vers `RESTIC_REPOSITORY` (stockage
objet S3 : Backblaze B2, Scaleway, OVH… ; clés `RESTIC_AWS_*`), rétention 7 jours / 4 semaines / 12 mois,
contrôle d'intégrité le dimanche. Échec → ntfy + e-mail. Sans `RESTIC_REPOSITORY` : rien (et bootstrap le signale).
**Restaurer une fois par trimestre** sur un dossier temporaire pour vérifier (procédure dans deploy).

### Trafic et surveillance : le projet `monitoring` (admin.ebgn.fr)

Un projet de la stack comme les autres (dépôt `friponetgalopin/monitoring`, servi sur admin.ebgn.fr), interne
(`public = false`), derrière le verrou par code (12 caractères). Il remplace un outil d'audience et un outil de supervision. Lecture seule : aucune
action sur les projets. stack-deploy lui donne ses droits tout seul : membre des groupes `caddy` (journaux en 640)
et `systemd-journal` (page Journal), sujet ntfy de la machine recopié dans `/home/monitoring/env`
(`MONITORING_NTFY_TOPIC`).

**Trafic** — lecture des logs Caddy (aucun script dans les sites, aucun cookie) :
- un timer toutes les 5 min lit `/var/log/caddy/*.access.log` (JSON, une ligne par requête) depuis la dernière
  position connue (par fichier : inode + offset) et range dans SQLite : jour, site, chemin, référent (domaine
  seulement), type d'appareil (mobile/ordinateur d'après le User-Agent) ;
- ne compte que les `GET` de pages HTML en 200 (pas `/static`, `/healthz`, `/api`, ni les fragments HTMX) ;
  robots écartés par une liste de signatures (bot, crawl, spider, preview, monitor, curl, python…) ;
- visiteurs uniques : empreinte `sha256(sel du jour + IP + User-Agent)` tronquée, sel régénéré chaque jour ;
  **l'IP n'est jamais stockée** ; Caddy efface ses logs bruts après 7 jours ; pages vues gardées 400 jours.

**Machine** — `psutil` + cgroups systemd, chaque minute (timer) :
- CPU, mémoire, disque, réseau du VPS ;
- par projet : mémoire (`/sys/fs/cgroup/system.slice/system-<p>.slice/<p>@<port>.service/memory.current`) et CPU
  (`cpu.stat`, différence de `usage_usec`) des deux instances de chaque projet de `/etc/stack/ports` ;
- disponibilité : `GET https://<domaine>/healthz` de chaque projet (domaine lu dans son site Caddy) ; deux échecs
  d'affilée → alerte ntfy, puis une autre au retour ; disque ≥ 90 % → alerte ;
- rétention : mesures à la minute 7 jours.

**Écrans** : accueil = vues et visiteurs des 30 derniers jours par site + état de chaque projet (vert/rouge,
mémoire) ; une page par site (pages, référents, appareils) ; une page machine (24 h) ; une page journal (les
100 dernières lignes de `journalctl` par projet ou pour Caddy, rechargées toutes les 5 s, sans les requêtes
réussies ; une trace d'erreur forme un seul bloc). Graphiques en **SVG rendu par le serveur** (aucune lib JS).

### Journaux et commandes utiles (SSH root)

```
journalctl -u '<p>@*' -f                 # application
journalctl -u stack-backup -n 50          # sauvegardes
tail -f /var/log/caddy/<p>.access.log     # requêtes HTTP (JSON)
systemctl list-timers                     # tâches planifiées
cat /etc/stack/ports                      # projets et ports
df -h / && free -h                        # disque, mémoire
```

## 15. Tests et captures

`uv run check` = `ruff check` + `ruff format --check` + `pytest`. C'est ce que lance la CI, et le garde-fou
refuse un `git push` tant qu'il n'est pas vert.

### Fixtures (`tests/conftest.py`)

- `data_dir` : `config.DATA_DIR` et `config.DB_PATH` redirigés vers un dossier temporaire, base initialisée.
- `client` : `TestClient(app)` sur cette base. `conn` : connexion directe pour préparer ou vérifier des données.
- Utilisateur connecté : une fixture `logged(client, conn)` qui crée l'utilisateur et pose le cookie de session.

### Ce qu'on teste

| Quoi | Comment |
|---|---|
| Chaque route | un test nominal (200, contenu attendu) + un test de refus (non connecté → 303/401, formulaire invalide → message, introuvable → 404) |
| Fragments HTMX | requête avec l'en-tête `HX-Request: true` ; vérifier qu'il n'y a pas de `<html` |
| Formulaires | succès → 303 + donnée en base ; erreur → message en français et valeur saisie conservée |
| Migrations | `tests/test_migration.py` : créer l'**ancien** schéma à la main, insérer, `db.init()` deux fois, vérifier |
| Logique pure | fonctions testées sans HTTP (calculs, répartitions, dates avec un `now` injecté) |
| Tâches planifiées | appeler la fonction de la sous-commande, vérifier l'effet et l'idempotence |
| Règles de la stack | `tests/test_rules.py` (fourni) : pas de CDN, pas de style/JS inline, pas de Node hors mobile/, fichiers < 400 lignes, vendor conforme |

Pas de mock, sauf les appels réseau sortants (e-mail, push, Stripe, APNs) : `monkeypatch.setattr(module, "send", fake)`.
Les tests doivent rester rapides (< 10 s au total) : pas de `sleep`, pas de navigateur dans pytest.

### Captures (`uv run shot`)

`uv run shot / /items /items/3` démarre un serveur temporaire sur `./data`, ouvre chaque page en 390×844 et en
1280×800 (densité 2) et écrit `shots/<page>-mobile.png` et `-desktop.png` (pleine page). Les regarder **avant de
conclure** : hiérarchie, débordements, alignements, états vides. `SHOT_WAIT=1500` pour laisser finir une
animation. Pour un écran connecté, prévoir une route de dev ou des données d'exemple (`uv run <p> seed`).

Première fois sur une machine : `uv run playwright install chromium`.

## 16. Écrire du code généré par l'IA qu'un humain comprend

Le code de ces projets est écrit en grande partie par Claude. Il doit pourtant pouvoir être lu, corrigé et repris
par un humain qui ouvre un fichier au hasard. Ces règles servent ce but ; les tests en vérifient une partie.

### Lisibilité

- **Localité** : ce qu'une page fait se lit dans son gabarit (attributs HTMX) et sa route. Pas de magie à
  distance (décorateurs maison, métaclasses, injection implicite, événements globaux non documentés).
- **Fichiers courts** (< 400 lignes, testé) ; un dossier = un seul type de chose ; un fichier de routes par zone.
- **Noms explicites** : identifiants en anglais (conventions Python/JS), mots du métier conservés s'ils sont plus
  clairs (`repas`, `créneau`) ; textes affichés, commentaires, commits et docs en **français**.
- **Commentaires** qui disent *pourquoi* (contrainte, choix, piège), jamais ce que le code dit déjà. Docstring
  d'une ligne en tête de chaque module.
- **Duplication tolérée jusqu'au troisième usage** ; on factorise ensuite, dans la zone concernée.
- **Pas d'abstraction anticipée** : pas de couche « service »/« repository » générique, pas de configuration pour
  un besoin qui n'existe pas, pas de paramètre jamais utilisé.
- **SQL écrit en clair** dans des fonctions nommées, pas d'ORM : un humain lit la requête telle qu'elle s'exécute.
- **Une seule façon de faire** chaque chose (motifs HTMX, routes, migrations) : celles de ce document.

### Prototype ou production

La frontière est l'ampleur des dégâts possibles, pas la complexité du code.
- **Prototype** : sous `/lab/…`, non lié depuis le site, non testé, le temps de valider une idée ; supprimé ou
  réécrit proprement ensuite. Jamais de données réelles d'utilisateurs.
- **Production** : tout ce qui touche des utilisateurs ou des données persistantes suit toutes les règles :
  tests, captures, migrations additives, revue du diff avant push.

### Les fichiers de suivi

| Fichier | Qui l'écrit | Quand |
|---|---|---|
| `PITCH.md` | la personne qui porte le projet | au début ; Claude ne le modifie pas sans le demander |
| `TODO.md` | Claude et nous | à chaque tâche identifiée, faite ou abandonnée (taille XS/S/M/L/XL) |
| `COLLABORATION.md` | Claude | à la fin de chaque session de travail : ce qui a été fait, décidé, et pourquoi |
| `REVIEW.md` | la personne qui teste | pendant la semaine de revue ; Claude transforme chaque retour en ligne de TODO.md |

`COLLABORATION.md` est lu en début de session pour ne pas refaire un débat déjà tranché. Une entrée par session,
datée, avec les décisions sous la forme `décision — pourquoi — alternative écartée`.

### Avant de pousser : relire le diff comme un humain

```
[ ] Le diff ne contient que ce qui était demandé (pas de reformatage massif, pas de fichier hors sujet)
[ ] Les noms et commentaires expliquent l'intention ; pas de code mort ni de print de débogage
[ ] Les cas d'erreur sont traités et testés ; aucune donnée utilisateur dans les logs
[ ] Les écrans touchés ont été capturés et regardés
[ ] COLLABORATION.md et stack.toml sont à jour
```

### Faire progresser la stack

Une erreur répétée de l'IA ou une bonne idée née dans un projet devient une règle de `STACK.md` dans le
boilerplate, un test de `test_rules.py` ou une vérification du garde-fou — pas une note dans un seul projet.
`STACK.md` reste court : une règle qui ne sert plus est retirée. Puis `scripts/init_project.py --mettre-a-jour`
dans chaque projet.

## 17. Créer un projet

Objectif : d'un modèle à une application en ligne sur `https://<nom>.<STACK_DOMAIN>`, en une session.

### 0. Ce que la personne fait (30 secondes, depuis son téléphone)

1. GitHub → `friponetgalopin/boilerplate` → **Use this template** → Create a new repository → propriétaire
   `friponetgalopin`, nom = `<nom>` (`[a-z][a-z0-9]{1,29}`), **Public**.
2. Ouvrir une session Claude sur ce nouveau dépôt.

(Les sessions Claude ne peuvent ni créer un dépôt ni poser un secret GitHub.) Dépôt privé : prévenir qu'il faudra
poser `VPS_HOST` et `VPS_SSH_KEY` en secrets du dépôt (offre gratuite).

### 1. PITCH.md

Le remplir avec la personne (une seule question groupée pour ce qui manque) : auteur, projet, problème, pour qui,
version minimale, fini quand (mesurable, atteignable en une semaine), hors scope. Puis en déduire, sans redemander,
ce qui relève de la technique : entités, écrans, public ou interne, tâches planifiées, PWA/notifications. Les
défauts (§5) s'appliquent à tout le reste.

### 2. Initialiser

```bash
python3 scripts/init_project.py <nom> --titre "<Titre>" [--domaine <domaine>]
uv lock && uv run vendor && uv run icons && uv run check
```
Le script remplace `__p__`/`__P__`/`__titre__`/`__domaine__` partout, retire ce qui ne sert qu'au boilerplate
(`infra/`, workflows commun, vps et test, `VERSION`) et ouvre le journal de `COLLABORATION.md`.

### 3. Construire

1. `stack.toml` (domaine, `public`, timers) ; `TODO.md` découpé depuis la version minimale du pitch.
2. Design : tokens dans `app/static/css/app.css` d'après le pitch, remplacer `icon.svg` puis `uv run icons`,
   un **écran de référence**, `uv run shot`, regarder, corriger.
3. Donnée personnelle dans le pitch ? **D'abord le verrou par code d'accès** (§8), avant tout autre écran.
   Puis schéma (`app/db.py`) + migration testée ; identification si nécessaire (`app/auth.py`, §8).
4. Par écran : test → route → gabarit → `uv run check` → `uv run shot` → commit, ligne cochée dans `TODO.md`.
5. Options : web push (§11), timers (stack.toml + sous-commande CLI), app mobile (§12, une fois le web stable).

### 4. Mettre en ligne

```bash
git add -A && git commit -m "Initialise <nom> depuis le boilerplate" && git push -u origin main
```
Le push déclenche le workflow commun : tests puis stack-deploy (utilisateur, ports, site Caddy, certificat), puis
une vérification depuis Internet : le domaine pointe-t-il vers le VPS, et `https://<domaine>/healthz` répond-il
`{"ok":true}` ? Le premier déploiement prend ~1 min de plus (certificat). En cas d'échec, l'onglet Actions dit
quoi corriger (DNS ou certificat). Domaine personnalisé : rappeler l'enregistrement DNS à créer.

### 5. Rendre la main

Mettre à jour `COLLABORATION.md` et `TODO.md`, puis résumer : URL, ce qui est fait, ce qui reste par rapport au
critère « Fini quand », secrets applicatifs à poser dans `/home/<nom>/env` sur le VPS.

### Mettre à jour un projet depuis le boilerplate

```bash
python3 scripts/init_project.py --mettre-a-jour <chemin d'un clone du boilerplate>
```
Recopie `STACK.md`, `.claude/hooks/garde_fou.py`, `.claude/settings.json`, `tests/test_rules.py` et
`app/vendoring.py` ; affiche les autres fichiers qui diffèrent (`CLAUDE.md`, `app/tasks.py`…) pour les reporter à
la main. Relire le diff, puis commit « Met à jour depuis le boilerplate vX ».

### Faire évoluer le boilerplate

Modifier `friponetgalopin/boilerplate` et vérifier que le workflow `test` passe (il initialise une copie et
lance `uv run check`). Le workflow commun étant suivi par `@main`, il s'applique tout de suite à tous les projets
(§13, « Mettre à jour la stack pour tous les projets »). Version courante : fichier `VERSION`, à augmenter à
chaque évolution (correctif 1.3.1 → 1.3.2, ajout 1.3 → 1.4).
