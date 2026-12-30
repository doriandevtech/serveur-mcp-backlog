# CLAUDE.md : serveur-mcp-backlog

Serveur MCP local en Python, en lecture seule, qui donne à Claude l'accès à un backlog et à ses
sprints.

## Règles

- Écrire en français, ton direct, sans tirets cadratins.
- Proposer un plan court et attendre la validation avant de coder une étape.
- Ne pas committer ni ajouter de dépendance sans demande explicite.
- Aucune donnée réelle : ce que lit le serveur est transmis à Claude. Les exemples et les démos
  restent fictifs.
- Tout calcul a un test. Un bug corrigé s'accompagne d'un test qui échouait avant.

## Architecture

- `source.py` : lecture des CSV, seule couche qui touche au disque. Jamais d'écriture.
- `requetes.py` : logique métier. Fonctions pures, sans I/O, sans horloge, sans import de `mcp`.
- `serveur.py` : outils et ressources MCP. Aucune logique métier.
- `__main__.py` : argument `--dossier`, transport stdio. Ne jamais utiliser `print` : stdout est
  réservé au protocole.

Les modèles `Ticket` et `Sprint`, la lecture des CSV et les calculs viennent de `suivi_sprint`
(suivi-sprint-cli 0.2.1). Les réutiliser, ne pas les recopier.

## Points d'attention

- Sur macOS, le `.venv` peut recevoir le drapeau `hidden`, ce qui fait ignorer le fichier `.pth`
  de l'installation éditable (`serveur-mcp-backlog` ne se lance plus). Les tests passent quand
  même. Solution de repli dans le README. Cause non identifiée.
- SDK `mcp` version 2 : la classe s'appelle `MCPServer`. Les tutoriels avec `FastMCP` décrivent la
  version 1.
- Une erreur attendue devient une `ToolError` (outil) ou une `ResourceError` (ressource). Pour
  toute autre exception, Claude ne voit qu'un message générique.
- La règle « seuls les sprints finis avant la date de référence entrent dans la moyenne » est dans
  la CLI de suivi-sprint, pas dans `metrics.py`. Il faut la reprendre dans `requetes.py`.

## Commandes

```bash
pytest
ruff check src tests && ruff format src tests
```

`ruff` s'installe à part : `pip install ruff`.

## Avancement

- [x] Étape 1 : `lire_ticket` (fait), puis `lister_tickets` avec filtres sprint, statut, assigné, texte
- [x] Étape 2 : `resumer_sprint`, `velocite`, `burndown`, avec des chiffres identiques à la CLI
- [x] Étape 3 : ressources `backlog://sprints` et `backlog://tickets/{id}`, tous les cas d'erreur
- [x] Étape 4 : README avec de vraies sorties, puis version 0.1.0
