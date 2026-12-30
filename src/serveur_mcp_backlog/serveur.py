"""Exposition MCP : outils et ressources. Aucune logique métier ici."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError, ToolError
from mcp.types import ToolAnnotations
from suivi_sprint.modeles import Sprint, Ticket

from serveur_mcp_backlog import __version__, requetes
from serveur_mcp_backlog.source import SourceCsv

LECTURE_SEULE = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)


def creer_serveur(dossier: Path) -> MCPServer:
    source = SourceCsv(dossier)
    serveur = MCPServer("backlog", version=__version__, log_level="WARNING")

    @serveur.tool(annotations=LECTURE_SEULE)
    def lire_ticket(id: str) -> Ticket:
        """Renvoie un ticket à partir de son identifiant exact, par exemple DEMO-1."""
        with _erreurs(ToolError):
            return requetes.trouver_ticket(source.tickets(), id)

    @serveur.tool(annotations=LECTURE_SEULE)
    def lister_tickets(
        sprint: str | None = None,
        statut: str | None = None,
        assigne: str | None = None,
        texte: str | None = None,
    ) -> list[Ticket]:
        """Liste les tickets, filtrés par sprint, statut, assigné ou texte du titre.

        Les filtres se cumulent. Statut possible : backlog, a_faire, en_cours, termine.
        Assigné : nom complet, sans tenir compte de la casse ni des accents. Texte : une
        partie du titre, avec les mêmes règles. Sprint : doit exister dans sprints.csv.
        Sans filtre, renvoie tout le backlog.
        """
        with _erreurs(ToolError):
            # sprints.csv n'est lu que si le filtre sprint est demandé.
            sprints = source.sprints() if sprint is not None else []
            return requetes.lister_tickets(
                sprints,
                source.tickets(),
                sprint=sprint,
                statut=statut,
                assigne=assigne,
                texte=texte,
            )

    @serveur.tool(annotations=LECTURE_SEULE)
    def velocite(n: int = 3, date_reference: date | None = None) -> requetes.VelociteSprints:
        """Vélocité de chaque sprint et moyenne glissante des sprints finis.

        Seuls les sprints finis avant la date de référence (par défaut : aujourd'hui)
        entrent dans la moyenne, sur les ``n`` derniers.
        """
        reference = date_reference or date.today()
        with _erreurs(ToolError):
            return requetes.calculer_velocite(
                source.sprints(), source.tickets(), reference=reference, n=n
            )

    @serveur.tool(annotations=LECTURE_SEULE)
    def burndown(sprint: str, jours_feries: list[date] | None = None) -> requetes.ResultatBurndown:
        """Burndown d'un sprint : restant, idéal et écart jour par jour.

        Écart = restant − idéal (positif = en retard). Les jours fériés sont exclus du calcul.
        """
        with _erreurs(ToolError):
            return requetes.burndown_sprint(
                source.sprints(), source.tickets(), sprint, jours_feries or ()
            )

    @serveur.tool(annotations=LECTURE_SEULE)
    def resumer_sprint(sprint: str, date_reference: date | None = None) -> requetes.ResumeSprint:
        """Vue d'ensemble d'un sprint : dates, état, périmètre, points terminés et restants,
        nombre de tickets par statut. La date de référence vaut aujourd'hui par défaut.
        """
        reference = date_reference or date.today()
        with _erreurs(ToolError):
            return requetes.resumer_sprint(
                source.sprints(), source.tickets(), sprint, reference=reference
            )

    @serveur.resource("backlog://sprints", mime_type="application/json")
    def ressource_sprints() -> str:
        """Sprints du backlog : nom, dates de début et de fin, capacité."""
        with _erreurs(ResourceError):
            sprints = source.sprints()
            return json.dumps([_sprint_en_dict(s) for s in sprints], ensure_ascii=False)

    @serveur.resource("backlog://tickets/{id}", mime_type="application/json")
    def ressource_ticket(id: str) -> str:
        """Fiche d'un ticket, à partir de son identifiant exact, par exemple DEMO-1."""
        with _erreurs(ResourceError):
            ticket = requetes.trouver_ticket(source.tickets(), id)
            return json.dumps(_ticket_en_dict(ticket), ensure_ascii=False)

    return serveur


def _sprint_en_dict(sprint: Sprint) -> dict[str, object]:
    return {
        "nom": sprint.nom,
        "debut": sprint.debut.isoformat(),
        "fin": sprint.fin.isoformat(),
        "capacite": sprint.capacite,
    }


def _ticket_en_dict(ticket: Ticket) -> dict[str, object]:
    return {
        "id": ticket.id,
        "titre": ticket.titre,
        "estimation": ticket.estimation,
        "statut": ticket.statut,
        "sprint": ticket.sprint,
        "assigne": ticket.assigne,
        "date_fin": ticket.date_fin.isoformat() if ticket.date_fin else None,
    }


@contextmanager
def _erreurs(type_mcp: type[Exception]) -> Iterator[None]:
    """Convertit une erreur attendue : sans cela, le SDK masque le message à Claude."""
    try:
        yield
    except requetes.ErreurBacklog as exc:
        raise type_mcp(str(exc)) from exc
