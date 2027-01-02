# Changelog

Toutes les modifications notables de ce projet sont listées ici.
Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).

## [0.1.1] - 2027-01-02

### Corrigé

- Un sprint finissant le 9999-12-31 ne provoque plus d'erreur interne (suivi-sprint-cli 0.2.2).

### Changé

- `suivi-sprint-cli` 0.2.2, épinglé par commit et non plus par tag.
- Message d'un CSV mal encodé : `sprints.csv : fichier non encodé en UTF-8`.
- CI : règles ruff élargies, contrôle du format, actions épinglées par SHA.

### Ajouté

- README : usage, messages d'erreur, sécurité et limites. `SECURITY.md`.

## [0.1.0] - 2026-12-30

Serveur MCP en lecture seule : cinq outils et deux ressources sur `backlog.csv` et `sprints.csv`.
