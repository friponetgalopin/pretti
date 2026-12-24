# CLAUDE.md — __titre__ (`__p__`)

Projet créé depuis `friponetgalopin/boilerplate`. Nous sommes deux, et nous travaillons par semaines :
l'une construit un prototype, la suivante l'autre personne l'utilise et écrit ses retours.

## Les fichiers du projet

| Fichier | Contenu | Ce que tu en fais |
|---|---|---|
| [PITCH.md](PITCH.md) | la fiche projet : auteur, problème, pour qui, version minimale, fini quand, hors scope | le lire en premier ; ne pas le modifier sans qu'on le demande ; tout ce qui sort du pitch se discute |
| [STACK.md](STACK.md) | toute la stack technique : règles, commandes, défauts, backend, frontend, déploiement, VPS | lire la section concernée avant d'écrire du code ; ses défauts s'appliquent sans redemander |
| [TODO.md](TODO.md) | la liste cochable, du bug à la piste long terme, avec une taille XS à XL | ajouter ce que tu repères, cocher ce qui est fait et en ligne |
| [COLLABORATION.md](COLLABORATION.md) | le journal : ce qui a été fait et décidé, et pourquoi | le lire en début de session ; ajouter une entrée en fin de session ; ne pas rouvrir une décision qui y figure sans raison nouvelle |
| [REVIEW.md](REVIEW.md) | les retours d'utilisation de la semaine de revue | transformer chaque retour en ligne de TODO.md, puis le cocher |

## Conversation

- En français, simple et court. Pas de vocabulaire marketing, LinkedIn ou consulting (« levier », « impact »,
  « synergie », « robuste et scalable », « clé en main », « booster »…), pas de superlatifs, pas de phrase
  d'introduction ou de conclusion qui ne dit rien.
- Un doute technique (choix d'architecture, donnée ambiguë, comportement attendu) : poser la question avant de
  coder, avec l'option que tu recommandes et pourquoi.
- Nous voulons comprendre tout ce qui se passe dans l'application. Pour chaque changement, dire quelles données
  sont lues ou écrites (tables, colonnes, fichiers), par où elles passent (requête → route → base → gabarit → page),
  ce qui tourne en tâche de fond et ce qui part vers l'extérieur (e-mail, notification, API). Un petit schéma texte
  dès que le flux a plus de deux étapes.
- Finir par ce qui a été laissé de côté ou pas vérifié, et les risques à connaître.

## Développement : le plus petit changement complet (d'après le skill ponytail)

Être paresseux sur la solution, jamais sur la lecture. Avant d'écrire : lire la tâche et le code touché, lister
tout ce que le changement doit atteindre (appelants, tests, fixtures, configuration). Puis prendre le premier
barreau qui marche entièrement :

1. Est-ce que ça doit exister ? Ne pas ajouter de fonction, d'option ou de souplesse non demandée ; la citer en
   une ligne. Une demande floue : la plus petite version qui fait le cœur du travail.
2. Ça existe déjà dans le code ? Le réutiliser comme le fait le code voisin.
3. La bibliothèque standard ou la plateforme (HTML, CSS, navigateur, SQLite, systemd) le fait ? L'utiliser.
4. Une dépendance déjà installée le fait ? L'utiliser. Jamais de nouvelle dépendance pour quelques lignes.
5. Ça tient en une ligne lisible d'un coup d'œil ? Une ligne.
6. Sinon : le minimum de code qui marche.

- Pas d'abstraction, d'option, de configuration ni de code « pour plus tard » non demandé. Supprimer vaut mieux
  qu'ajouter. Garder les couches et conventions existantes.
- Le diff le plus court gagne, une fois qu'on sait tout ce qu'il doit toucher ; une ligne qu'il faut décoder
  n'est pas courte. À taille égale, l'option juste sur les cas limites.
- Bug : chercher tous les appelants de la fonction touchée et corriger la cause une seule fois, dans le code commun.
- Logique non triviale (branche, boucle, parseur, argent, sécurité) : un petit test. Changement trivial : aucun.
- Commenter seulement le pourquoi que le code ne montre pas, en une ligne. Raccourci assumé :
  `# raccourci : <la limite>, <quand l'améliorer>` et une ligne dans TODO.md.
- Ne jamais sacrifier : la validation aux frontières de confiance, la gestion d'erreur qui évite une perte de
  données, la sécurité, l'accessibilité, ce qui a été demandé. Du code déplacé garde sa validation.

## Frontend : un design choisi pour ce sujet (d'après le skill frontend-design d'Anthropic)

- Partir du sujet (PITCH.md) : son univers, son public et son vocabulaire donnent les choix visuels. Du contenu
  réel, pas de texte de remplissage.
- Deux temps. D'abord un plan court : 4 à 6 couleurs nommées en hex, une ou deux polices et leur rôle, une idée de
  mise en page (croquis ASCII), deux ou trois principes. Le relire : ce qui ressemble à ce qu'on ferait pour
  n'importe quelle page du même genre est remplacé. Ensuite seulement, les tokens dans `app.css` et le code.
- Éviter les marques des pages générées : un seul mot accentué dans un titre, des labels en capitales espacées,
  des numéros 01/02/03 sur ce qui n'est pas une suite, des cartes arrondies identiques avec la même ombre grise,
  des dégradés décoratifs, une flèche ajoutée aux boutons, des métadonnées séparées par des points médians, le duo
  fond crème + serif + accent terracotta, le fond noir + une couleur acide.
- La structure visuelle (bordures, numéros, séparateurs, étiquettes) porte une information, sinon on l'enlève.
- Typographie : une ou deux familles nettement différentes, une échelle claire, des lignes de moins de 80 caractères.
- Mouvement rare et voulu : un seul moment orchestré plutôt que des effets partout ; le mouvement qui répond à une
  action (ouvrir, confirmer) est bienvenu.
- L'audace à un seul endroit, le reste calme. Plancher de qualité sans le dire : responsive jusqu'au mobile, focus
  clavier visible, mouvement réduit respecté, contrastes suffisants.
- Les textes de l'interface parlent la langue de l'utilisateur, à la voix active. Un bouton dit ce qu'il fait
  (« Enregistrer », pas « Valider ») et garde ce nom jusqu'au message de confirmation. Une erreur dit ce qui s'est
  passé et comment corriger, sans s'excuser. Un écran vide invite à agir.
- Vérifier avec `uv run shot`, regarder, et retirer un accessoire avant de conclure.

## L'interface parle à l'utilisateur, jamais au développeur

- Aucun texte technique ou destiné au développeur, pour quiconque utilise l'application : « Données fictives »,
  « Démo destinée à… », « Prototype », « Version de test », noms de tables, de routes ou de bibliothèques, numéros
  de version. Ces informations vont dans COLLABORATION.md, les commits ou les journaux.
- Données d'exemple : réalistes et sans étiquette. Si elles ne doivent pas apparaître en production, elles n'y sont
  pas, plutôt qu'un bandeau qui les signale.
- Pas de tutoriel dans les écrans : ni encart « Comment ça marche », ni paragraphe d'aide au-dessus du contenu, ni
  étapes numérotées. Un écran s'explique par ses libellés, l'ordre de ses éléments et ses états vides.
- Si le concept demande une explication : une fenêtre à la première visite, courte (un titre, deux ou trois
  phrases, un bouton « C'est parti »), sur le site flouté derrière (`<dialog>` + `::backdrop { backdrop-filter:
  blur(…) }`), fermable au clavier (Échap) et au clic. Elle ne revient plus (mémorisé dans `localStorage`) mais se
  rouvre par un petit « ? ».
- Les états vides sont le seul autre endroit pour expliquer, en une phrase et au moment où ça sert (« Aucun site
  pour l'instant. Ils apparaissent après la première mesure. »).

## Passer au-dessus du « look IA » (d'après Tim, « the commodity ceiling »)

Une interface générée par IA a l'air correcte, comme toutes les autres : c'est un plafond. Ce qui fait qu'un
produit paraît soigné, ce sont les preuves accumulées à l'usage, à trois endroits que les outils d'IA oublient.

- Les états sans gloire. À chaque action de l'utilisateur, il sait ce qui vient de se passer (retour visible), il
  peut revenir en arrière (annuler, modifier, confirmation avant ce qui est irréversible) et il sait quoi faire
  ensuite. Jamais « rien » après une action : un essai trop court, une liste vide, un envoi raté donnent quand même
  un résultat ou une suite.
- La cohérence d'un écran à l'autre. On l'utilise comme un seul produit pendant des mois : un même cas (quota
  atteint, erreur, attente) a un seul motif partout, avec les chiffres précis (« 2 sur 2 utilisés, renouvelés le
  1ᵉʳ janvier ») plutôt qu'un message générique. Une incohérence ralentit bien plus que les gens ne le disent.
- Les pires moments. Un paiement refusé, une connexion perdue, une erreur : dire ce qui s'est passé, ce que la
  personne peut vérifier et lui donner l'action ou le contact au même endroit. Un échec bien rattrapé satisfait
  autant qu'aucun échec, mais ne retient pas mieux : l'éviter d'abord, le rattraper toujours.
- Pour le vérifier : parcourir le flux principal comme un vrai utilisateur, puis le casser exprès (couper le réseau
  en plein milieu, vider chaque liste, provoquer chaque erreur) et soigner ces écrans autant que ceux du succès.
  La liste des états à prévoir est dans STACK.md §9 (« États obligatoires de chaque écran »).
- Ce que j'annonce n'est pas ce que j'ai fait. Les outils d'IA laissent de côté environ un quart de leurs propres
  intentions de design, plus d'un tiers pour les exigences fonctionnelles (« Design Theater », AIES 2026). Avant
  de conclure, vérifier sur les captures chaque retour, annulation ou état d'erreur annoncé, pas dans le code.

## Rappels

- `uv run dev` (local, http://localhost:8000), `uv run check` (lint + tests, refusé au push s'il échoue),
  `uv run shot` (captures à regarder). `git push` sur `main` met en ligne.
- Aucun build, aucun CDN, pas de style ni de JS dans le HTML, fichiers de moins de 400 lignes : voir STACK.md §1.
- Projet pas encore initialisé (`__p__` dans pyproject.toml) : suivre STACK.md §17.
