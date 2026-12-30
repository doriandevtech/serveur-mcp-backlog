import shutil
from pathlib import Path

import pytest

EXEMPLES = Path(__file__).resolve().parent.parent / "exemples"


@pytest.fixture
def donnees(tmp_path: Path) -> Path:
    """Copie des exemples : un test peut l'abîmer sans toucher au dépôt."""
    return Path(shutil.copytree(EXEMPLES, tmp_path / "donnees"))
