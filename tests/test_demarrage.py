"""Démarrage réel : sous-processus, transport stdio, arguments."""

import asyncio
import sys
import tomllib
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters

from serveur_mcp_backlog import __version__
from serveur_mcp_backlog.__main__ import lire_arguments


def test_serveur_repond_en_stdio(donnees):
    parametres = StdioServerParameters(
        command=sys.executable,
        args=["-m", "serveur_mcp_backlog", "--dossier", str(donnees)],
        env={"PYTHONPATH": str(Path(__file__).resolve().parent.parent / "src")},
    )

    async def action():
        async with Client(parametres) as client:
            return await client.call_tool("lire_ticket", {"id": "DEMO-1"})

    assert asyncio.run(action()).structured_content["id"] == "DEMO-1"


def test_dossier_absent(tmp_path, capsys):
    with pytest.raises(SystemExit) as sortie:
        lire_arguments(["--dossier", str(tmp_path / "absent")])
    assert sortie.value.code == 2
    assert "dossier introuvable" in capsys.readouterr().err


def test_version_identique_dans_pyproject():
    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    assert tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]["version"] == __version__
