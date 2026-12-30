"""Lecture des CSV. Seule couche qui touche au disque, et uniquement en lecture."""

from __future__ import annotations

import csv
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

from suivi_sprint.backlog import lire_backlog
from suivi_sprint.csvutils import ErreurDonnees
from suivi_sprint.modeles import Sprint, Ticket
from suivi_sprint.sprints import lire_sprints

from serveur_mcp_backlog.requetes import ErreurBacklog

T = TypeVar("T")


class SourceCsv:
    """Dossier contenant ``backlog.csv`` et ``sprints.csv``.

    Les fichiers sont relus à chaque appel : une modification faite avec
    suivi-sprint-cli est visible sans redémarrer le serveur.
    """

    def __init__(self, dossier: Path) -> None:
        self._dossier = dossier

    def tickets(self) -> list[Ticket]:
        return _lire(lire_backlog, self._dossier / "backlog.csv")

    def sprints(self) -> list[Sprint]:
        return _lire(lire_sprints, self._dossier / "sprints.csv")


def _lire(lecteur: Callable[[Path], list[T]], chemin: Path) -> list[T]:
    """Traduit les erreurs de lecture en message clair, sans le chemin complet du poste."""
    try:
        return lecteur(chemin)
    except ErreurDonnees as exc:
        repere = f"{chemin.name}, ligne {exc.ligne}" if exc.ligne else chemin.name
        raise ErreurBacklog(f"{repere} : {exc.detail}") from exc
    except FileNotFoundError as exc:
        raise ErreurBacklog(
            f"fichier {chemin.name} introuvable dans le dossier de données"
        ) from exc
    except UnicodeDecodeError as exc:
        raise ErreurBacklog(f"{chemin.name} n'est pas encodé en UTF-8") from exc
    except (OSError, csv.Error) as exc:
        raise ErreurBacklog(f"{chemin.name} est illisible ({type(exc).__name__})") from exc
