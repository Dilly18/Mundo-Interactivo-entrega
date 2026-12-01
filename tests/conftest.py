import pytest

from backend.config import RUTA_PUEBLO, VARIABLES
from backend.world import cargar_pueblo


@pytest.fixture(autouse=True)
def entorno_aislado(monkeypatch):
    """Las pruebas nunca leen el .env real, así no pueden gastar API ni usar tu key."""
    for modulo in ("backend.run", "backend.probar"):
        monkeypatch.setattr(f"{modulo}.load_dotenv", lambda *a, **k: False)
    for variable in [*VARIABLES.values(), "GEMINI_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY"]:
        monkeypatch.delenv(variable, raising=False)


@pytest.fixture(scope="session")
def pueblo():
    return cargar_pueblo(RUTA_PUEBLO)
