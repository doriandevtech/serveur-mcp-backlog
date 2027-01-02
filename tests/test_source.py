"""Cas d'erreur de la lecture des CSV : chaque message nomme le fichier, sans le chemin du poste."""

import pytest

from serveur_mcp_backlog.requetes import ErreurBacklog
from serveur_mcp_backlog.source import SourceCsv


def test_backlog_absent(donnees):
    (donnees / "backlog.csv").unlink()
    with pytest.raises(ErreurBacklog) as info:
        SourceCsv(donnees).tickets()
    assert str(info.value) == "fichier backlog.csv introuvable dans le dossier de données"
    assert str(donnees) not in str(info.value)


def test_sprints_absent(donnees):
    (donnees / "sprints.csv").unlink()
    with pytest.raises(ErreurBacklog, match="fichier sprints.csv introuvable"):
        SourceCsv(donnees).sprints()


def test_sprints_vide(donnees):
    (donnees / "sprints.csv").write_text("", encoding="utf-8")
    with pytest.raises(ErreurBacklog) as info:
        SourceCsv(donnees).sprints()
    assert str(info.value) == "sprints.csv, ligne 1 : fichier vide ou sans en-tête"


def test_colonne_manquante(donnees):
    (donnees / "sprints.csv").write_text(
        "nom,debut,fin\nS1,2027-01-04,2027-01-15\n", encoding="utf-8"
    )
    with pytest.raises(ErreurBacklog) as info:
        SourceCsv(donnees).sprints()
    assert str(info.value) == "sprints.csv, ligne 1 : colonnes manquantes : capacite"


def test_colonne_inconnue(donnees):
    texte = (donnees / "backlog.csv").read_text(encoding="utf-8")
    (donnees / "backlog.csv").write_text(
        texte.replace("id,titre", "id,jira_key,titre", 1), encoding="utf-8"
    )
    with pytest.raises(ErreurBacklog) as info:
        SourceCsv(donnees).tickets()
    assert str(info.value) == "backlog.csv, ligne 1 : colonnes inconnues : jira_key"


def test_ligne_avec_trop_de_colonnes_cite_son_numero(donnees):
    with (donnees / "backlog.csv").open("a", encoding="utf-8") as f:
        f.write("DEMO-9,Titre,1,a_faire,,,,en_trop\n")
    with pytest.raises(ErreurBacklog) as info:
        SourceCsv(donnees).tickets()
    assert str(info.value) == "backlog.csv, ligne 9 : trop de colonnes"


def test_identifiant_en_double_cite_la_ligne(donnees):
    with (donnees / "backlog.csv").open("a", encoding="utf-8") as f:
        f.write("DEMO-1,Doublon,1,a_faire,,,\n")
    with pytest.raises(ErreurBacklog) as info:
        SourceCsv(donnees).tickets()
    assert str(info.value) == "backlog.csv, ligne 9 : id « DEMO-1 » en double"


def test_fichier_pas_en_utf8(donnees):
    (donnees / "sprints.csv").write_bytes(
        "nom,debut,fin,capacité\nS1,2027-01-04,2027-01-15,12\n".encode("latin-1")
    )
    with pytest.raises(ErreurBacklog) as info:
        SourceCsv(donnees).sprints()
    assert str(info.value) == "sprints.csv : fichier non encodé en UTF-8"


def test_fichier_illisible_quand_c_est_un_dossier(donnees):
    (donnees / "backlog.csv").unlink()
    (donnees / "backlog.csv").mkdir()
    with pytest.raises(ErreurBacklog) as info:
        SourceCsv(donnees).tickets()
    assert str(info.value) == "backlog.csv est illisible (IsADirectoryError)"


def test_les_csv_ne_changent_jamais_apres_les_lectures(donnees):
    avant = {nom: (donnees / nom).read_bytes() for nom in ("backlog.csv", "sprints.csv")}
    source = SourceCsv(donnees)
    source.tickets()
    source.sprints()
    apres = {nom: (donnees / nom).read_bytes() for nom in ("backlog.csv", "sprints.csv")}
    assert apres == avant
