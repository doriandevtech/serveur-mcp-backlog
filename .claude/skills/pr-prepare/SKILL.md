---
name: pr-prepare
description: Préparer une pull request pour serveur-mcp-backlog : branche dédiée, vérification des tests et du lint, commits au format du projet, titre et description. À utiliser quand l'utilisateur demande d'ouvrir une PR, de préparer une PR ou de pousser une branche pour revue.
---

# Préparer une pull request : serveur-mcp-backlog

Cible : `main`. Ne jamais pousser directement sur `main`.

## 1. Vérifier l'état local

```bash
git status
git branch --show-current
git log --oneline main..HEAD
```

- Si la branche courante est `main` : créer une branche avant tout (étape 2).
- Si `git status` montre des fichiers non voulus, les exclure. Ne jamais ajouter `.venv/`, `depart.tar.gz`, `data/` ni de secrets.

## 2. Créer la branche

Nom : `type/sujet-court` en minuscules, avec les mêmes types que les commits (`feat`, `fix`, `test`, `refactor`, `docs`, `chore`).

```bash
git switch -c feat/nom-du-sujet
```

## 3. Tests et lint

```bash
./.venv/bin/python -m pytest -q
./.venv/bin/ruff check src tests && ./.venv/bin/ruff format --check src tests
```

Une PR ne s'ouvre pas si les tests ou le lint échouent. Noter le nombre de tests et le résultat.

## 4. Commits

Utiliser le skill `commit-message` pour chaque commit. Un commit = un changement cohérent qui passe `pytest`.

```bash
git log --format='%s' main..HEAD
```

Chaque première ligne doit respecter `type(périmètre): description`.

## 5. Pousser

```bash
git push -u origin HEAD
```

## 6. Ouvrir la PR

Titre : la première ligne du commit si la PR n'en contient qu'un, sinon un résumé du lot au même format.

Corps (modèle) :

```markdown
## Résumé

- Ce qui change, en une ligne par point.
- Le pourquoi, si ce n'est pas évident.

## Tests

- Nombre de tests et résultat de `pytest`.
- Lint : résultat de `ruff check` et `ruff format --check`.

## Points d'attention

- Changement de format CSV (à signaler : il casse les données existantes).
- Changement d'interface (outil, ressource, code d'erreur).
- Rien à signaler si ce n'est pas le cas.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

```bash
gh pr create --base main --head <branche> --title "<titre>" --body "<corps>"
```

## 7. Avant de pousser et d'ouvrir la PR

Demander confirmation à l'utilisateur : pousser une branche et ouvrir une PR sont des actions visibles hors de la machine. Ne pas les faire sans son accord explicite.

## Règles du projet à rappeler dans la PR si elles sont concernées

- Modifier un format de CSV est un changement cassant : le signaler.
- Pas de nouvelle dépendance sans accord explicite.
- Un bug corrigé s'accompagne d'un test qui échouait avant la correction.
