"""Point d'entrée : ``serveur-mcp-backlog --dossier DOSSIER``."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from serveur_mcp_backlog import __version__
from serveur_mcp_backlog.serveur import creer_serveur


def lire_arguments(argv: Sequence[str] | None = None) -> Path:
    """Renvoie le dossier de données. Quitte avec le code 2 s'il n'existe pas."""
    parseur = argparse.ArgumentParser(
        prog="serveur-mcp-backlog",
        description="Serveur MCP en lecture seule sur un backlog CSV (transport stdio).",
    )
    parseur.add_argument(
        "--dossier",
        type=Path,
        required=True,
        help="dossier contenant backlog.csv et sprints.csv",
    )
    parseur.add_argument("--version", action="version", version=__version__)
    dossier = parseur.parse_args(argv).dossier
    if not dossier.is_dir():
        parseur.error(f"dossier introuvable : {dossier}")
    return dossier


def main() -> None:
    # stdout est réservé au protocole MCP : ne jamais y écrire avec print.
    creer_serveur(lire_arguments()).run(transport="stdio")


if __name__ == "__main__":
    main()
