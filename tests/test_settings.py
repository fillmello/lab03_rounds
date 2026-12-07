import pytest

from src.settings import Settings


@pytest.mark.parametrize(
    ("informada", "esperada"),
    [
        # Formatos entregues por Render, Railway e Heroku: sem driver, o SQLAlchemy usaria psycopg2.
        ("postgres://u:s@host:5432/db", "postgresql+psycopg://u:s@host:5432/db"),
        ("postgresql://u:s@host:5432/db", "postgresql+psycopg://u:s@host:5432/db"),
        ("postgresql+psycopg://u:s@host/db", "postgresql+psycopg://u:s@host/db"),
        ("sqlite:///./moeda_estudantil.db", "sqlite:///./moeda_estudantil.db"),
    ],
)
def test_database_url_de_provedor_em_nuvem_usa_o_driver_psycopg3(informada, esperada):
    assert Settings(database_url=informada, _env_file=None).database_url == esperada
