"""Tests de la logique de filtrage : fonctions pures, sans fichier ni serveur."""

from datetime import date

import pytest
from suivi_sprint.modeles import Sprint, Ticket

from serveur_mcp_backlog import requetes


def _ticket(id, titre="Titre", statut="a_faire", sprint="S1", assigne="Alice"):
    return Ticket(
        id=id,
        titre=titre,
        estimation=3,
        statut=statut,
        sprint=sprint,
        assigne=assigne,
        date_fin=date(2027, 1, 8) if statut == "termine" else None,
    )


TICKETS = [
    _ticket("A-1", "Créer la page de connexion", statut="termine", sprint="S1", assigne="Alice"),
    _ticket("A-2", "Valider le formulaire", statut="en_cours", sprint="S1", assigne="Bob"),
    _ticket("A-3", "Envoyer l'e-mail", statut="a_faire", sprint="S2", assigne="Alice"),
    _ticket("A-4", "Journaliser les erreurs", statut="backlog", sprint=None, assigne=None),
]


def ids(tickets):
    return [t.id for t in tickets]


def test_sans_filtre_renvoie_tout_dans_l_ordre_d_origine():
    assert ids(requetes.filtrer_tickets(TICKETS)) == ["A-1", "A-2", "A-3", "A-4"]


def test_filtre_par_sprint():
    assert ids(requetes.filtrer_tickets(TICKETS, sprint="S1")) == ["A-1", "A-2"]


def test_filtre_par_statut():
    assert ids(requetes.filtrer_tickets(TICKETS, statut="termine")) == ["A-1"]


def test_filtre_par_assigne():
    assert ids(requetes.filtrer_tickets(TICKETS, assigne="Alice")) == ["A-1", "A-3"]


def test_filtre_par_texte_sans_tenir_compte_de_la_casse():
    assert ids(requetes.filtrer_tickets(TICKETS, texte="CONNEXION")) == ["A-1"]


def test_filtre_par_texte_avec_tiret():
    assert ids(requetes.filtrer_tickets(TICKETS, texte="e-mail")) == ["A-3"]


def test_filtres_combines_sont_cumulatifs():
    resultat = requetes.filtrer_tickets(TICKETS, sprint="S1", assigne="Alice")
    assert ids(resultat) == ["A-1"]


SPRINTS_FILTRE = [
    Sprint("S1", date(2027, 1, 4), date(2027, 1, 15), 12),
    Sprint("S2", date(2027, 1, 18), date(2027, 1, 29), 12),
]


def test_sprint_inconnu_est_refuse_avec_les_sprints_connus():
    with pytest.raises(requetes.ErreurBacklog) as info:
        requetes.lister_tickets(SPRINTS_FILTRE, TICKETS, sprint="S9")
    assert "sprint inconnu « S9 » (sprints connus : S1, S2)" in str(info.value)


def test_combinaison_valide_sans_resultat_renvoie_liste_vide():
    assert requetes.lister_tickets(SPRINTS_FILTRE, TICKETS, sprint="S2", statut="termine") == []


def test_filtre_assigne_ignore_la_casse_et_les_accents():
    resultat = requetes.lister_tickets(SPRINTS_FILTRE, TICKETS, assigne="alice")
    assert ids(resultat) == ["A-1", "A-3"]


def test_filtre_assigne_ignore_les_accents_du_nom():
    tickets = [_ticket("B-1", assigne="Renée"), _ticket("B-2", assigne="Renee")]
    assert ids(requetes.filtrer_tickets(tickets, assigne="renee")) == ["B-1", "B-2"]
    assert ids(requetes.filtrer_tickets(tickets, assigne="Renée")) == ["B-1", "B-2"]


def test_filtre_assigne_exige_le_nom_complet():
    assert requetes.lister_tickets(SPRINTS_FILTRE, TICKETS, assigne="Ali") == []


def test_filtre_texte_ignore_les_accents():
    assert ids(requetes.lister_tickets(SPRINTS_FILTRE, TICKETS, texte="creer")) == ["A-1"]


def test_lister_tickets_sans_sprint_n_exige_pas_sprints_csv():
    assert ids(requetes.lister_tickets([], TICKETS, statut="termine")) == ["A-1"]


def test_velocite_compte_les_points_termines_et_moyenne_les_sprints_finis():
    # Données de exemples/ : S1 finit le 15/01, S2 le 29/01.
    sprints = [
        Sprint("S1", date(2027, 1, 4), date(2027, 1, 15), 12),
        Sprint("S2", date(2027, 1, 18), date(2027, 1, 29), 12),
    ]
    # Mêmes tickets et estimations que exemples/backlog.csv.
    tickets = [
        Ticket("DEMO-1", "Créer", 5, "termine", "S1", "Alice", date(2027, 1, 8)),
        Ticket("DEMO-2", "Valider", 3, "termine", "S1", "Bob", date(2027, 1, 11)),
        Ticket("DEMO-3", "Envoyer", 2, "en_cours", "S1", "Alice", None),
        Ticket("DEMO-4", "Journaliser", 3, "a_faire", "S1", "Bob", None),
        Ticket("DEMO-5", "Exporter", 5, "a_faire", "S2", None, None),
    ]

    resultat = requetes.calculer_velocite(sprints, tickets, reference=date(2027, 1, 30), n=3)

    assert resultat.par_sprint == {"S1": 8, "S2": 0}
    assert resultat.moyenne == 4.0


# Sprints et tickets de exemples/ (sprints.csv et backlog.csv).
SPRINTS_EXEMPLES = [
    Sprint("S1", date(2027, 1, 4), date(2027, 1, 15), 12),
    Sprint("S2", date(2027, 1, 18), date(2027, 1, 29), 12),
]
TICKETS_EXEMPLES = [
    Ticket("DEMO-1", "Créer la page de connexion", 5, "termine", "S1", "Alice", date(2027, 1, 8)),
    Ticket("DEMO-2", "Valider le formulaire", 3, "termine", "S1", "Bob", date(2027, 1, 11)),
    Ticket("DEMO-3", "Envoyer l'e-mail", 2, "en_cours", "S1", "Alice", None),
    Ticket("DEMO-4", "Journaliser les erreurs", 3, "a_faire", "S1", "Bob", None),
    Ticket("DEMO-5", "Exporter le tableau", 5, "a_faire", "S2", None, None),
]


def test_resumer_sprint_donne_perimetre_restant_et_statuts():
    resume = requetes.resumer_sprint(
        SPRINTS_EXEMPLES, TICKETS_EXEMPLES, "S1", reference=date(2027, 1, 30)
    )
    assert resume.nom == "S1"
    assert resume.debut == date(2027, 1, 4)
    assert resume.fin == date(2027, 1, 15)
    assert resume.capacite == 12
    assert resume.etat == "terminé"
    assert resume.perimetre == 13
    assert resume.points_termines == 8
    assert resume.points_restants == 5
    assert resume.par_statut == {"backlog": 0, "a_faire": 1, "en_cours": 1, "termine": 2}
    assert resume.avertissements == ()


def test_resumer_sprint_etat_selon_la_date_de_reference():
    def etat(reference):
        return requetes.resumer_sprint(
            SPRINTS_EXEMPLES, TICKETS_EXEMPLES, "S1", reference=reference
        ).etat

    assert etat(date(2027, 1, 1)) == "à venir"
    assert etat(date(2027, 1, 3)) == "à venir"
    assert etat(date(2027, 1, 4)) == "en cours"
    assert etat(date(2027, 1, 10)) == "en cours"
    assert etat(date(2027, 1, 15)) == "en cours"
    assert etat(date(2027, 1, 16)) == "terminé"


def test_resumer_sprint_sans_ticket_ne_plante_pas():
    sprints = [Sprint("S3", date(2027, 2, 1), date(2027, 2, 12), 10)]
    resume = requetes.resumer_sprint(sprints, TICKETS_EXEMPLES, "S3", reference=date(2027, 1, 30))
    assert resume.perimetre == 0
    assert resume.points_restants == 0
    assert resume.par_statut == {"backlog": 0, "a_faire": 0, "en_cours": 0, "termine": 0}
    assert resume.etat == "à venir"


def test_resumer_sprint_inconnu_liste_les_sprints_connus():
    with pytest.raises(requetes.ErreurBacklog) as info:
        requetes.resumer_sprint(
            SPRINTS_EXEMPLES, TICKETS_EXEMPLES, "X", reference=date(2027, 1, 30)
        )
    assert "sprint inconnu « X » (sprints connus : S1, S2)" in str(info.value)


def test_burndown_correspond_aux_chiffres_de_la_cli():
    # python -m suivi_sprint burndown S1 --dossier exemples
    resultat = requetes.burndown_sprint(SPRINTS_EXEMPLES, TICKETS_EXEMPLES, "S1")
    assert resultat.perimetre == 13
    assert [p.restant for p in resultat.points] == [13, 13, 13, 13, 8, 5, 5, 5, 5, 5]
    assert [p.ideal for p in resultat.points] == pytest.approx(
        [11.7, 10.4, 9.1, 7.8, 6.5, 5.2, 3.9, 2.6, 1.3, 0.0]
    )
    assert [p.ecart for p in resultat.points] == pytest.approx(
        [1.3, 2.6, 3.9, 5.2, 1.5, -0.2, 1.1, 2.4, 3.7, 5.0]
    )


def test_burndown_exclut_les_jours_feries():
    # python -m suivi_sprint burndown S1 --dossier exemples --jours-feries 2027-01-06
    resultat = requetes.burndown_sprint(
        SPRINTS_EXEMPLES, TICKETS_EXEMPLES, "S1", jours_feries=[date(2027, 1, 6)]
    )
    assert [p.jour for p in resultat.points][2] == date(2027, 1, 7)
    assert [p.restant for p in resultat.points] == [13, 13, 13, 8, 5, 5, 5, 5, 5]
    # La CLI arrondit à un décimal : tolérance de 0,05.
    assert [p.ideal for p in resultat.points] == pytest.approx(
        [11.6, 10.1, 8.7, 7.2, 5.8, 4.3, 2.9, 1.4, 0.0], abs=0.05
    )


def test_burndown_sprint_inconnu_est_refuse():
    with pytest.raises(requetes.ErreurBacklog, match="sprint inconnu « X »"):
        requetes.burndown_sprint(SPRINTS_EXEMPLES, TICKETS_EXEMPLES, "X")


def test_velocite_sprint_en_cours_n_entre_pas_dans_la_moyenne():
    sprints = [
        Sprint("S1", date(2027, 1, 4), date(2027, 1, 15), 12),
        Sprint("S2", date(2027, 1, 18), date(2027, 1, 29), 12),
    ]
    tickets = [
        Ticket("DEMO-1", "Créer", 5, "termine", "S1", "Alice", date(2027, 1, 8)),
        Ticket("DEMO-2", "Valider", 3, "termine", "S1", "Bob", date(2027, 1, 11)),
        Ticket("DEMO-5", "Exporter", 5, "a_faire", "S2", None, None),
    ]
    # Au 20/01, S2 est en cours : seul S1 (8 pts) entre dans la moyenne.
    assert requetes.calculer_velocite(sprints, tickets, date(2027, 1, 20), n=3).moyenne == 8.0
    # Au 01/02, S2 est fini : la moyenne vaut (8 + 0) / 2.
    assert requetes.calculer_velocite(sprints, tickets, date(2027, 2, 1), n=3).moyenne == 4.0


def test_velocite_refuse_une_fenetre_nulle_ou_negative():
    with pytest.raises(requetes.ErreurBacklog, match="strictement positif"):
        requetes.calculer_velocite([], [], reference=date(2027, 1, 30), n=0)


def test_statut_inconnu_est_refuse_avec_les_valeurs_attendues():
    with pytest.raises(requetes.ErreurBacklog) as info:
        requetes.filtrer_tickets(TICKETS, statut="fini")
    message = str(info.value)
    assert "statut inconnu « fini »" in message
    assert "backlog, a_faire, en_cours, termine" in message


def test_burndown_jusqu_a_la_derniere_date_possible():
    sprint = Sprint("S9", date(9999, 12, 30), date.max, None)

    resultat = requetes.burndown_sprint([sprint], [], "S9")

    assert [p.jour for p in resultat.points] == [date(9999, 12, 30), date.max]
