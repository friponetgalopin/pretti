# COLLABORATION

Journal de tout ce qui est fait sur le projet, en particulier les décisions techniques. Il sert à ne jamais se
poser deux fois la même question : le lire avant de commencer une session, ajouter une entrée à la fin.
La plus récente en haut. Une décision qui s'écarte d'un défaut de STACK.md (§5) est obligatoirement notée ici.

Format d'une entrée :

```
## AAAA-MM-JJ — sujet (qui)

- Fait : ce qui a changé, du point de vue de l'utilisateur puis des données (tables, routes, tâches).
- Décision : ce qui a été choisi — pourquoi — ce qui a été écarté.
- Question ouverte : ce qui reste à trancher, et par qui.
- À suivre : → TODO.md
```

<!-- entrées -->

## 2026-12-24 — Première version : objets, voisins, prêts (Claude)

- Fait, pour l'utilisateur : code d'accès → prénom (ou inscription : prénom, rue, contact) → objets des voisins du plus
  proche au plus lointain, recherche et filtre par tag → demande → accord ou refus → contacts montrés → retour noté.
- Fait, côté données : tables `user`, `item`, `item_tag`, `loan`, `attempt`, index FTS5 `item_fts` (nom, description) ;
  photos en WebP dans `DATA_DIR/uploads`, servies par `/photos/<nom>`. Aucune tâche de fond.

```
/inscription, /profil → geo.search → data.geopf.fr (rue sans numéro) → user.address, lat, lon (arrondis à ~100 m)
/objets (POST)        → photos.save → uploads/<uuid>.webp            → item, item_tag
/ , /partials/objets  → catalogue.nearby (FTS5, tag, distance)       → _objets.html
/objets/3/demander    → loan « demande » → /prets/7/accepter → « accepte » → /prets/7/rendu → « rendu »
```

- Décision : verrou par code sur tout le site — il y a des prénoms, des rues et des contacts (STACK.md §1 règle 11) —
  écarté : site ouvert. `public = false` puisque rien n'est lisible sans le code.
- Décision : prénom choisi dans une liste, sans mot de passe — défaut « interne » de STACK.md §8, et l'app installée sur
  iPhone n'a pas les cookies de Safari : il faut pouvoir se retrouver en un geste. Limite : qui a le code peut prendre
  le prénom d'un autre — écarté pour l'instant : lien magique par e-mail (demande un SMTP).
- Décision : géocodage public de l'IGN, appelé par le serveur — sans clé, français, et c'est ce qui permet de trier par
  distance. Le numéro est retiré avant l'envoi et jamais gardé. Plusieurs réponses : la personne
  choisit dans la liste. Service en panne : inscription acceptée, sans distance —
  écartés : adresse en texte libre (pas de tri), position GPS du téléphone (trop précise, demande une permission).
- Décision : contact (téléphone ou e-mail) montré aux deux personnes seulement tant que le prêt est en cours.
- Décision : « un seul prêt à la fois par objet » est garanti par un index unique, pas par le code — deux instances
  tournent en prod.
- Dépendance : `pillow` (photos : redresser, réduire, retirer la position GPS).
- Design : l'étiquette nouée à un objet, dont la pointe fait un toit de maison (logo, tags, écrans d'entrée) ; vichy
  bleu, étiquettes beurre, actions framboise ; Shantell Sans (titres) et Atkinson Hyperlegible (lecture) à la place
  d'Inter ; un dessin par tag quand il n'y a pas de photo.
- Boilerplate, à y reporter : `db.connect()` sans `check_same_thread=False` donne des erreurs 500 dès que plusieurs
  requêtes se croisent (FastAPI change de thread) ; police préchargée avec `?v=` mais appelée sans dans le CSS, donc
  téléchargée deux fois ; `uv run shot` ne se connectait pas (cookies ajoutés dans `app/tasks.py`).
- Question ouverte : les rubriques « À confirmer » de PITCH.md, à relire par la personne qui porte le projet.
- À suivre : → TODO.md

## 2026-12-24 — Création

- Projet `pretti` initialisé depuis friponetgalopin/boilerplate v1.6.2, domaine `pretti.ebgn.fr`.

