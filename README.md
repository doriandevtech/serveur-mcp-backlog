# serveur-mcp-backlog

Serveur MCP local, en lecture seule, qui permet à Claude de consulter un backlog de tickets et de
suivre des sprints. Il lit deux fichiers CSV, au format de
[suivi-sprint-cli](https://github.com/doriandevtech/suivi-sprint-cli), et réutilise ses calculs.

Claude ne peut rien modifier : le serveur ne fait que lire les fichiers.

![Architecture : les CSV sont lus par source.py, les calculs sont dans requetes.py, et serveur.py expose les outils à Claude](docs/architecture.svg)

![Rendu de la réponse de l'outil burndown sur les données fictives (ce n'est pas une capture de Claude Code)](docs/capture-burndown.png)

**Données :** utilisez des données fictives, ou des données que vous avez le droit de transmettre à
Claude. Ce que lit le serveur est envoyé à Claude. Le dossier `exemples/` contient un jeu fictif.

## Outils et ressources

| Nom | Type | Rôle |
| --- | --- | --- |
| `lire_ticket` | Outil | Renvoie un ticket à partir de son identifiant, par exemple `DEMO-1`. |
| `lister_tickets` | Outil | Liste les tickets, filtrés par sprint, statut, assigné ou texte du titre. |
| `resumer_sprint` | Outil | Dates, état, périmètre, points terminés et restants d'un sprint. |
| `velocite` | Outil | Vélocité de chaque sprint et moyenne glissante des sprints terminés. |
| `burndown` | Outil | Restant, idéal et écart jour par jour pour un sprint. |
| `backlog://sprints` | Ressource | Liste des sprints, avec leurs dates et leur capacité. |
| `backlog://tickets/{id}` | Ressource | Fiche d'un ticket, par exemple `backlog://tickets/DEMO-1`. |

Les outils `resumer_sprint` et `velocite` prennent une date de référence. Par défaut, c'est la date
du jour. Les exemples ci-dessous fixent `2027-01-30` pour rester reproductibles.

## Installation

Prérequis : Python 3.11 ou plus. Vérifiez avec `python3 --version`. Si la version est plus ancienne,
utilisez une version récente, par exemple `python3.12`.

```bash
git clone https://github.com/doriandevtech/serveur-mcp-backlog.git
cd serveur-mcp-backlog
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

`pytest` doit afficher `57 passed`.

## Brancher le serveur sur Claude Code

Depuis le dossier du projet :

```bash
claude mcp add backlog -- "$PWD/.venv/bin/serveur-mcp-backlog" --dossier "$PWD/exemples"
```

Dans Claude Code, `/mcp` doit afficher `backlog` connecté, avec cinq outils. Demandez ensuite :
« Lis le ticket DEMO-1 ».

Si le dossier `.venv` a reçu le drapeau macOS `hidden`, la commande ci-dessus ne trouve pas le
paquet. Lancez alors le module directement, avec `PYTHONPATH` :

```bash
claude mcp add backlog -e PYTHONPATH="$PWD/src" -- \
  "$PWD/.venv/bin/python" -m serveur_mcp_backlog --dossier "$PWD/exemples"
```

Pour brancher vos propres données, remplacez `$PWD/exemples` par le dossier qui contient vos deux
fichiers.

## Format des données

Deux fichiers, dans le même dossier.

`backlog.csv`, une ligne par ticket :

```csv
id,titre,estimation,statut,sprint,assigne,date_fin
DEMO-1,Créer la page de connexion,5,termine,S1,Alice,2027-01-08
DEMO-3,Envoyer l'e-mail de bienvenue,2,en_cours,S1,Alice,
```

- `statut` : `backlog`, `a_faire`, `en_cours` ou `termine`.
- `date_fin` : obligatoire pour un ticket `termine`, au format AAAA-MM-JJ.

`sprints.csv`, une ligne par sprint :

```csv
nom,debut,fin,capacite
S1,2027-01-04,2027-01-15,12
S2,2027-01-18,2027-01-29,12
```

Le serveur refuse une colonne inconnue et renvoie le fichier et le numéro de ligne en cause.

## Exemples

Les sorties ci-dessous viennent d'une exécution réelle sur `exemples/`. Elles sont données telles
quelles.

### « Que reste-t-il dans S1 ? » : `resumer_sprint`

```json
{
  "nom": "S1",
  "debut": "2027-01-04",
  "fin": "2027-01-15",
  "capacite": 12,
  "etat": "terminé",
  "perimetre": 13,
  "points_termines": 8,
  "points_restants": 5,
  "par_statut": {
    "backlog": 0,
    "a_faire": 1,
    "en_cours": 1,
    "termine": 2
  },
  "avertissements": []
}
```

Le périmètre de S1 fait 13 points. 8 sont terminés, donc 5 restent.

### « Quelle est notre vélocité ? » : `velocite`

```json
{
  "par_sprint": {
    "S1": 8,
    "S2": 0
  },
  "moyenne": 4.0,
  "avertissements": []
}
```

Seuls les sprints finis avant la date de référence entrent dans la moyenne. Ici, S1 et S2 sont
finis, donc la moyenne vaut (8 + 0) / 2 = 4,0.

### « S1 est-il en retard ? » : `burndown`

Le détail jour par jour est long. Voici le début et la fin :

```json
{
  "sprint": "S1",
  "perimetre": 13,
  "points": [
    {"jour": "2027-01-04", "restant": 13, "ideal": 11.7, "ecart": 1.3},
    {"jour": "2027-01-05", "restant": 13, "ideal": 10.4, "ecart": 2.6},
    {"jour": "2027-01-08", "restant": 8, "ideal": 6.5, "ecart": 1.5},
    {"jour": "2027-01-11", "restant": 5, "ideal": 5.2, "ecart": -0.2},
    {"jour": "2027-01-15", "restant": 5, "ideal": 0.0, "ecart": 5.0}
  ],
  "avertissements": []
}
```

L'écart vaut restant moins idéal. Un écart positif veut dire en retard. Le 15 janvier, S1 finit
avec 5 points restants pour un idéal de 0 : l'écart est de +5,0, donc S1 a fini en retard.

Les chiffres de `velocite` et de `burndown` sont identiques à ceux de la CLI `suivi-sprint` sur les
mêmes données. `resumer_sprint` n'a pas d'équivalent dans la CLI.

## Développement

```bash
source .venv/bin/activate
pip install ruff
pytest
ruff check src tests && ruff format --check src tests
```

Les calculs sont dans `requetes.py`, sans lecture de fichier ni horloge. Les outils et ressources
sont dans `serveur.py`. La lecture des CSV est dans `source.py`, la seule couche qui touche au
disque.

## Licence

MIT, voir [LICENSE](LICENSE).
