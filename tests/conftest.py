import pytest

from backend.config import RUTA_PUEBLO
from backend.world import cargar_pueblo


@pytest.fixture(scope="session")
def pueblo():
    return cargar_pueblo(RUTA_PUEBLO)
