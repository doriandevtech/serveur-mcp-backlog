"""Logique métier. Fonctions pures : ni I/O, ni horloge, ni protocole MCP."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date

from suivi_sprint.backlog import STATUTS
from suivi_sprint.metrics import ResultatBurndown, burndown, moyenne_glissante, velocites
from suivi_sprint.modeles import Sprint, Ticket


class ErreurBacklog(Exception):
    """Erreur attendue, dont le message est destiné à l'utilisateur."""


@dataclass(frozen=True)
class VelociteSprints:
    par_sprint: dict[str, int]
    moyenne: float | None
    avertissements: tuple[str, ...]


@dataclass(frozen=True)
class ResumeSprint:
    nom: str
    debut: date
    fin: date
    capacite: int | None
    etat: str
    perimetre: int
    points_termines: int
    points_restants: int
    par_statut: dict[str, int]
    avertissements: tuple[str, ...]


def trouver_sprint(sprints: Sequence[Sprint], nom: str) -> Sprint:
    for sprint in sprints:
        if sprint.nom == nom:
            return sprint
    connus = ", ".join(sorted(s.nom for s in sprints)) or "aucun"
    raise ErreurBacklog(f"sprint inconnu « {nom} » (sprints connus : {connus})")


def etat_sprint(sprint: Sprint, reference: date) -> str:
    """« terminé » si la fin est avant la référence, « en cours » si elle la couvre."""
    if sprint.fin < reference:
        return "terminé"
    if sprint.debut <= reference:
        return "en cours"
    return "à venir"


def burndown_sprint(
    sprints: Sequence[Sprint],
    tickets: Sequence[Ticket],
    nom: str,
    jours_feries: Iterable[date] = (),
) -> ResultatBurndown:
    return burndown(trouver_sprint(sprints, nom), tickets, jours_feries)


def resumer_sprint(
    sprints: Sequence[Sprint], tickets: Sequence[Ticket], nom: str, reference: date
) -> ResumeSprint:
    """Vue d'ensemble d'un sprint.

    ``points_termines`` suit la même règle que la vélocité (statut ``termine``).
    ``points_restants`` vaut périmètre moins points terminés, sans tenir compte
    des dates de fin : le burndown, lui, tient compte des dates.
    """
    sprint = trouver_sprint(sprints, nom)
    rattaches = [t for t in tickets if t.sprint == nom]
    perimetre = sum(t.estimation or 0 for t in rattaches)
    termines = sum(t.estimation or 0 for t in rattaches if t.statut == "termine")
    return ResumeSprint(
        nom=sprint.nom,
        debut=sprint.debut,
        fin=sprint.fin,
        capacite=sprint.capacite,
        etat=etat_sprint(sprint, reference),
        perimetre=perimetre,
        points_termines=termines,
        points_restants=perimetre - termines,
        par_statut={s: sum(1 for t in rattaches if t.statut == s) for s in STATUTS},
        avertissements=burndown(sprint, tickets).avertissements,
    )


def calculer_velocite(
    sprints: Sequence[Sprint], tickets: Sequence[Ticket], reference: date, n: int
) -> VelociteSprints:
    """Vélocité de chaque sprint, et moyenne glissante des sprints finis.

    Comme la CLI, seuls les sprints qui finissent avant ``reference`` entrent
    dans la moyenne, et on garde les ``n`` derniers. La date de référence est
    un paramètre : cette fonction ne lit pas l'horloge.
    """
    if n <= 0:
        raise ErreurBacklog(f"n doit être strictement positif (reçu : {n})")
    resultat = velocites(sprints, tickets)
    finis = [s for s in sorted(sprints, key=lambda s: s.debut) if s.fin < reference]
    valeurs = [resultat.par_sprint[s.nom] for s in finis]
    return VelociteSprints(
        par_sprint=resultat.par_sprint,
        moyenne=moyenne_glissante(valeurs, n),
        avertissements=resultat.avertissements,
    )


def trouver_ticket(tickets: Sequence[Ticket], identifiant: str) -> Ticket:
    for ticket in tickets:
        if ticket.id == identifiant:
            return ticket
    raise ErreurBacklog(f"ticket inconnu « {identifiant} »")


def _normaliser(texte: str) -> str:
    """Minuscules sans accents : « Créer » et « creer » deviennent « creer »."""
    decompose = unicodedata.normalize("NFKD", texte)
    sans_accents = "".join(c for c in decompose if not unicodedata.combining(c))
    return sans_accents.casefold()


def filtrer_tickets(
    tickets: Sequence[Ticket],
    sprint: str | None = None,
    statut: str | None = None,
    assigne: str | None = None,
    texte: str | None = None,
) -> list[Ticket]:
    """Tickets qui satisfont tous les filtres fournis, dans l'ordre d'origine.

    Un filtre à ``None`` ne restreint rien. ``assigne`` doit donner le nom complet,
    sans tenir compte de la casse ni des accents. ``texte`` cherche une partie du
    titre, avec les mêmes règles. Cette fonction ne vérifie pas que le sprint existe.
    """
    if statut is not None and statut not in STATUTS:
        attendus = ", ".join(STATUTS)
        raise ErreurBacklog(f"statut inconnu « {statut} » (attendus : {attendus})")
    cible = _normaliser(assigne) if assigne is not None else None
    motif = _normaliser(texte) if texte is not None else None
    return [
        t
        for t in tickets
        if (sprint is None or t.sprint == sprint)
        and (statut is None or t.statut == statut)
        and (cible is None or (t.assigne is not None and _normaliser(t.assigne) == cible))
        and (motif is None or motif in _normaliser(t.titre))
    ]


def lister_tickets(
    sprints: Sequence[Sprint],
    tickets: Sequence[Ticket],
    sprint: str | None = None,
    statut: str | None = None,
    assigne: str | None = None,
    texte: str | None = None,
) -> list[Ticket]:
    """Comme ``filtrer_tickets``, mais refuse un sprint qui n'existe pas.

    Sans cette vérification, un sprint inconnu donnerait une liste vide, comme
    un sprint sans ticket : Claude ne pourrait pas faire la différence.
    """
    if sprint is not None:
        trouver_sprint(sprints, sprint)
    return filtrer_tickets(tickets, sprint=sprint, statut=statut, assigne=assigne, texte=texte)
