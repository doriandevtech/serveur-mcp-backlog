"""Tests du protocole : un client MCP en mémoire appelle le vrai serveur."""

import asyncio
import json

import pytest
from mcp import Client
from mcp.shared.exceptions import MCPError

from serveur_mcp_backlog.serveur import creer_serveur


def lire_ressource(dossier, uri):
    async def _lire():
        async with Client(creer_serveur(dossier)) as client:
            return await client.read_resource(uri)

    try:
        return asyncio.run(_lire())
    except BaseExceptionGroup as groupe:
        # anyio enveloppe l'erreur MCP dans un ExceptionGroup : on la déballe.
        exc = groupe
        while isinstance(exc, BaseExceptionGroup):
            exc = exc.exceptions[0]
        raise exc from None


def contenu_json(resultat):
    return json.loads(resultat.contents[0].text)


def test_ressources_et_modele_sont_annonces(donnees):
    async def _lister():
        async with Client(creer_serveur(donnees)) as client:
            ressources = await client.list_resources()
            modeles = await client.list_resource_templates()
            return (
                [str(r.uri) for r in ressources.resources],
                [m.uri_template for m in modeles.resource_templates],
            )

    uris, modeles = asyncio.run(_lister())
    assert "backlog://sprints" in uris
    assert "backlog://tickets/{id}" in modeles


def test_ressource_sprints_donne_les_sprints_en_json(donnees):
    assert contenu_json(lire_ressource(donnees, "backlog://sprints")) == [
        {"nom": "S1", "debut": "2027-01-04", "fin": "2027-01-15", "capacite": 12},
        {"nom": "S2", "debut": "2027-01-18", "fin": "2027-01-29", "capacite": 12},
    ]


def test_ressource_ticket_donne_la_meme_fiche_que_lire_ticket(donnees):
    fiche = contenu_json(lire_ressource(donnees, "backlog://tickets/DEMO-1"))
    assert fiche == appeler(donnees, "lire_ticket", id="DEMO-1").structured_content


def test_ressource_ticket_inconnu_donne_un_message_clair(donnees):
    with pytest.raises(MCPError) as info:
        lire_ressource(donnees, "backlog://tickets/X")
    assert "ticket inconnu « X »" in info.value.error.message


def test_ressource_sprints_sans_fichier_donne_un_message_clair(donnees):
    (donnees / "sprints.csv").unlink()
    with pytest.raises(MCPError) as info:
        lire_ressource(donnees, "backlog://sprints")
    message = info.value.error.message
    assert "fichier sprints.csv introuvable dans le dossier de données" in message
    assert str(donnees) not in message


def test_ressource_ticket_avec_csv_abime_cite_le_fichier_et_la_ligne(donnees):
    texte = (donnees / "backlog.csv").read_text(encoding="utf-8")
    (donnees / "backlog.csv").write_text(
        texte.replace("DEMO-1,Créer la page de connexion,5,termine", "DEMO-1,Créer,5,fini"),
        encoding="utf-8",
    )
    with pytest.raises(MCPError) as info:
        lire_ressource(donnees, "backlog://tickets/DEMO-2")
    assert "backlog.csv, ligne 2 : statut inconnu « fini »" in info.value.error.message


def appeler(dossier, outil, **arguments):
    async def _appeler():
        async with Client(creer_serveur(dossier)) as client:
            return await client.call_tool(outil, arguments)

    return asyncio.run(_appeler())


def test_lire_ticket(donnees):
    resultat = appeler(donnees, "lire_ticket", id="DEMO-1")
    assert resultat.structured_content == {
        "id": "DEMO-1",
        "titre": "Créer la page de connexion",
        "estimation": 5,
        "statut": "termine",
        "sprint": "S1",
        "assigne": "Alice",
        "date_fin": "2027-01-08",
    }


def test_lister_tickets_filtre_par_sprint_et_assigne(donnees):
    resultat = appeler(donnees, "lister_tickets", sprint="S1", assigne="Alice")
    ids = [t["id"] for t in resultat.structured_content["result"]]
    assert ids == ["DEMO-1", "DEMO-3"]


def test_lister_tickets_sprint_et_statut_combines(donnees):
    resultat = appeler(donnees, "lister_tickets", sprint="S1", statut="termine")
    ids = [t["id"] for t in resultat.structured_content["result"]]
    assert ids == ["DEMO-1", "DEMO-2"]


def test_lister_tickets_sprint_inconnu_donne_un_message_clair(donnees):
    resultat = appeler(donnees, "lister_tickets", sprint="S9")
    assert resultat.is_error
    assert "sprint inconnu « S9 » (sprints connus : S1, S2)" in resultat.content[0].text


def test_lister_tickets_statut_inconnu_donne_un_message_clair(donnees):
    resultat = appeler(donnees, "lister_tickets", statut="fini")
    assert resultat.is_error
    assert "statut inconnu « fini »" in resultat.content[0].text


def test_velocite_donne_les_memes_chiffres_que_la_cli(donnees):
    # Même résultat que : python -m suivi_sprint velocite --dossier exemples --date 2027-01-30
    resultat = appeler(donnees, "velocite", date_reference="2027-01-30")
    assert resultat.structured_content == {
        "par_sprint": {"S1": 8, "S2": 0},
        "moyenne": 4.0,
        "avertissements": [],
    }


def test_burndown_outil_donne_les_chiffres_de_la_cli(donnees):
    resultat = appeler(donnees, "burndown", sprint="S1")
    contenu = resultat.structured_content
    assert contenu["perimetre"] == 13
    assert len(contenu["points"]) == 10
    assert contenu["points"][0]["jour"] == "2027-01-04"
    assert contenu["points"][4]["restant"] == 8


def test_burndown_outil_sprint_inconnu_donne_un_message_clair(donnees):
    resultat = appeler(donnees, "burndown", sprint="X")
    assert resultat.is_error
    assert "sprint inconnu « X »" in resultat.content[0].text


def test_resumer_sprint_outil(donnees):
    resultat = appeler(donnees, "resumer_sprint", sprint="S1", date_reference="2027-01-30")
    contenu = resultat.structured_content
    assert contenu["etat"] == "terminé"
    assert contenu["perimetre"] == 13
    assert contenu["points_restants"] == 5
    assert contenu["par_statut"] == {"backlog": 0, "a_faire": 1, "en_cours": 1, "termine": 2}


def test_velocite_n_nul_donne_un_message_clair(donnees):
    resultat = appeler(donnees, "velocite", date_reference="2027-01-30", n=0)
    assert resultat.is_error
    assert "strictement positif" in resultat.content[0].text


def test_ticket_inconnu_donne_un_message_clair(donnees):
    resultat = appeler(donnees, "lire_ticket", id="X")
    assert resultat.is_error
    assert "ticket inconnu « X »" in resultat.content[0].text


def test_outil_avec_csv_absent_donne_le_message_de_la_source(donnees):
    (donnees / "backlog.csv").unlink()
    resultat = appeler(donnees, "lister_tickets")
    assert resultat.is_error
    assert "fichier backlog.csv introuvable dans le dossier de données" in resultat.content[0].text


def test_lecture_seule_appels_d_outils_et_de_ressources(donnees):
    avant = {nom: (donnees / nom).read_bytes() for nom in ("backlog.csv", "sprints.csv")}
    appeler(donnees, "lire_ticket", id="DEMO-1")
    appeler(donnees, "lister_tickets", sprint="S1")
    appeler(donnees, "velocite", date_reference="2027-01-30")
    appeler(donnees, "burndown", sprint="S1")
    appeler(donnees, "resumer_sprint", sprint="S1", date_reference="2027-01-30")
    lire_ressource(donnees, "backlog://sprints")
    lire_ressource(donnees, "backlog://tickets/DEMO-1")
    apres = {nom: (donnees / nom).read_bytes() for nom in ("backlog.csv", "sprints.csv")}
    assert apres == avant
