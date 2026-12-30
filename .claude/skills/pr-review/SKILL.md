---
name: pr-review
description: Faire la revue d'une pull request ou de modifications en cours sur serveur-mcp-backlog, en français, par ordre de gravité (lecture seule, calculs, protocole MCP, tests, conventions). À utiliser quand l'utilisateur demande de relire, reviewer ou vérifier une PR ou un diff avant fusion.
---

# Revue de PR : serveur-mcp-backlog

## 1. Récupérer le diff

- PR existante : `gh pr view <numéro>` puis `gh pr diff <numéro>`.
- Modifications locales : `git diff main...HEAD` (ou `git diff` si rien n'est commité).
- Lire les fichiers complets autour des changements, pas seulement le diff.

## 2. Ordre de priorité

Classer chaque constat dans un de ces niveaux, du plus grave au plus léger.

### a. Lecture seule et protocole

- Seul `source.py` touche au disque, et uniquement en lecture. Toute écriture (`open` en écriture, `write`, `unlink`, `ecrire_backlog`) est bloquante.
- Aucun `print` : stdout est réservé au protocole MCP. Les messages passent par les exceptions ou les logs sur stderr.
- Une erreur attendue doit devenir une `ToolError` (outil) ou une `ResourceError` (ressource), via le gestionnaire `_erreurs`. Une autre exception laisse Claude sans message utile.
- Les outils ont l'annotation `LECTURE_SEULE` et ne contiennent aucune logique métier : ils délèguent à `requetes`.

### b. Calculs (`requetes.py`)

- Les fonctions restent pures : pas d'I/O, pas de lecture de l'horloge (la date de référence est un paramètre), pas d'import de `mcp`.
- Seuls les sprints finis avant la date de référence entrent dans la moyenne (`fin < reference`), comme dans la CLI `suivi-sprint`.
- Le signe du burndown reste `restant − idéal` (positif = en retard), si le changement le touche.
- Cas limites à vérifier : sprint sans ticket, ticket terminé sans estimation, fenêtre `n` nulle ou négative, statut hors `STATUTS`.
- Les chiffres doivent rester identiques à la CLI `suivi-sprint` sur `exemples/`.

### c. Tests

- Tout calcul nouveau ou modifié a un test, y compris les cas limites.
- Un bug corrigé a un test qui échouait avant la correction.
- Les tests utilisent `donnees` (copie de `exemples/`) ou des objets construits en mémoire, jamais un chemin réel.
- Lancer `./.venv/bin/python -m pytest -q` et noter le résultat.

### d. Conventions

- Code, docstrings, messages et aide en français. Pas de tirets cadratins dans les textes.
- Annotations de types sur les fonctions publiques.
- Lignes ≤ 100 caractères. Lancer `./.venv/bin/ruff check src tests` et `./.venv/bin/ruff format --check src tests`.
- Aucune dépendance ajoutée sans accord (`pyproject.toml`).
- Titre de PR et messages de commit au format `type(périmètre): description`.

## 3. Format du rapport

Répondre en français, dans cet ordre :

1. **Verdict** : approuver, demander des modifications, ou bloquer (une seule phrase).
2. **Constats** : une liste par niveau (a à d), du plus grave au plus léger. Pour chaque constat : fichier et ligne (`src/serveur_mcp_backlog/requetes.py:42`), ce qui ne va pas, et pourquoi c'est un problème.
3. **Vérifications faites** : tests et lint lancés, et leur résultat, fichiers relus.
4. **Ce qui n'a pas été vérifié** : par exemple un outil qu'on n'a pas pu appeler.

Ne pas signaler de style qui n'est pas dans les conventions ci-dessus. Ne pas proposer de refactoring qui ne corrige pas un défaut.

## 4. Publier la revue

Ne poster de commentaire sur la PR (`gh pr review`, `gh pr comment`) que si l'utilisateur le demande.
