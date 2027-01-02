---
name: commit-message
description: Rédiger un message de commit pour serveur-mcp-backlog, au format `type(périmètre): description` en français. À utiliser quand l'utilisateur demande un message de commit, ou avant de committer des modifications.
---

# Message de commit : serveur-mcp-backlog

## Format de la première ligne

`type(périmètre): description`

- En français, à l'impératif, en minuscules, sans point final.
- 72 caractères maximum.
- Exemple : `feat(requetes): filtre les tickets par sprint, statut, assigné et texte`

## Types autorisés

- `feat` : nouvelle fonctionnalité visible (outil, filtre, calcul)
- `fix` : correction d'un bug
- `test` : ajout ou modification de tests uniquement
- `refactor` : réorganisation sans changement de comportement
- `docs` : README, CLAUDE.md, commentaires
- `chore` : configuration, `.gitignore`, `pyproject.toml`, CI, dépendances

## Périmètres

- `requetes` : logique métier pure
- `source` : lecture des CSV
- `serveur` : outils et ressources MCP
- `main` : point d'entrée, option `--dossier`, transport stdio
- `exemples` : données fictives
- `config` : `pyproject.toml`, CI, `.gitignore`
- `docs` : CLAUDE.md, README

Si le changement touche plusieurs périmètres, choisis celui qui porte l'intention. Si rien ne convient, ne l'invente pas : demande.

## Corps du message

- Optionnel, séparé de la première ligne par une ligne vide.
- Explique le **pourquoi**, pas le **quoi** (le diff montre déjà le quoi).
- Termine par la ligne de co-auteur, séparée du reste par une ligne vide. Indique le modèle qui
  rédige réellement ce commit (ex. `Claude Sonnet 5.6`), jamais un nom recopié d'un ancien commit :

```
Co-Authored-By: Claude <nom et version du modèle> <noreply@anthropic.com>
```

## Avant de rédiger

1. `git status` et `git diff --staged` (ou `git diff` si rien n'est indexé) pour voir ce qui va être committé.
2. Vérifier qu'un seul changement cohérent est présent. Sinon, proposer de découper en plusieurs commits.
3. Vérifier qu'aucun de ces fichiers n'est dans le diff : `.venv/`, `depart.tar.gz`, `data/`.
4. Lancer `./.venv/bin/python -m pytest -q` et `./.venv/bin/ruff check src tests` : un commit doit passer les tests et le lint.

## Ne pas committer sans demande

Rédiger le message ne déclenche pas le commit. Ne lance `git commit` que si l'utilisateur le demande explicitement.

## Exemple complet

```
feat(serveur): expose l'outil velocite

La vélocité et la moyenne glissante étaient calculées mais pas accessibles
depuis un client MCP. L'outil lit les sprints et les tickets, puis délègue
le calcul à requetes.calculer_velocite, qui ne lit pas l'horloge.

Co-Authored-By: Claude <nom et version du modèle> <noreply@anthropic.com>
```
