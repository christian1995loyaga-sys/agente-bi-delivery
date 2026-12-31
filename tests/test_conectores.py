import json
from urllib.error import HTTPError

import pandas as pd
import pytest

from etl_bi import conectores
from etl_bi.conectores import leer_csv, leer_varias, mapear_columnas, normalizar_link
from etl_bi.notificar import construir_payload


def test_links_para_compartir_se_vuelven_descarga_directa():
    assert normalizar_link("https://docs.google.com/spreadsheets/d/ABC_123/edit#gid=42") == \
        "https://docs.google.com/spreadsheets/d/ABC_123/export?format=csv&gid=42"
    assert normalizar_link("https://drive.google.com/file/d/XYZ/view?usp=sharing") == \
        "https://drive.google.com/uc?export=download&id=XYZ"
    assert normalizar_link("https://www.dropbox.com/s/a/b.csv?dl=0").endswith("dl=1")
    assert normalizar_link("s3://bucket/datos.csv") == "s3://bucket/datos.csv"


def test_leer_varios_formatos_y_unir(tmp_path):
    df = pd.DataFrame({"id": [1, 2], "name": ["a", "b"]})
    df.to_csv(tmp_path / "a.csv", index=False)
    df.to_parquet(tmp_path / "b.parquet")
    df.to_json(tmp_path / "c.json", orient="records")
    unidos = leer_varias(f"{tmp_path}/a.csv, {tmp_path}/b.parquet\n{tmp_path}/c.json")
    assert len(unidos) == 6


def test_mapeo_de_columnas(monkeypatch):
    monkeypatch.setenv("ETL_MAPEO_COLUMNAS", json.dumps({"menus": {"precio": "price"}}))
    df = mapear_columnas(pd.DataFrame({"precio": [1]}), "menus")
    assert list(df.columns) == ["price"]
    monkeypatch.setenv("ETL_MAPEO_COLUMNAS", "{malo")
    with pytest.raises(ValueError, match="JSON válido"):
        mapear_columnas(df, "menus")


DATOS = {"kpis": {"restaurantes": 10, "ciudades": 2, "precio_promedio_plato": 9.5, "score_promedio": 4.5},
         "ejecucion": {"datos": "PRUEBA"},
         "resumen": {"titular": "Titular", "recomendaciones": ["r1", "r2"]}}


@pytest.mark.parametrize("url,clave", [
    ("https://hooks.slack.com/services/T/B/X", "text"),
    ("https://discord.com/api/webhooks/1/abc", "content"),
    ("https://acme.webhook.office.com/webhookb2/x", "attachments"),
    ("https://mi-api.com/hook", "reporte"),
])
def test_payload_segun_destino(url, clave):
    payload = construir_payload(url, DATOS, "https://ejemplo.com/")
    assert clave in payload
    assert "Titular" in json.dumps(payload, ensure_ascii=False)


def test_fuente_db_con_sqlite_y_sql_personalizado(tmp_path, monkeypatch):
    pytest.importorskip("sqlalchemy")
    import sqlite3
    from pathlib import Path

    from etl_bi.config import Config
    from etl_bi.extract import extraer

    raiz = Path(__file__).resolve().parents[1] / "plantillas"
    con = sqlite3.connect(tmp_path / "x.db")
    pd.read_csv(raiz / "restaurants.csv").rename(columns={"name": "nombre"}).to_sql("locales", con, index=False)
    pd.read_csv(raiz / "menus.csv").to_sql("platos", con, index=False)
    con.close()
    cfg = Config()
    cfg.fuente, cfg.db_url = "db", f"sqlite:///{tmp_path / 'x.db'}"
    cfg.sql_restaurantes = "SELECT *, nombre AS name FROM locales"
    cfg.tabla_menus = "platos"
    restaurantes, menus = extraer(cfg)
    assert len(restaurantes) == 2 and len(menus) == 3


def _simular_descarga(monkeypatch, codigo, fallas):
    """read_csv responde `codigo` las primeras `fallas` veces; no se espera de verdad."""
    llamadas, esperas = [], []

    def read_csv(origen, **_):
        llamadas.append(origen)
        if len(llamadas) <= fallas:
            raise HTTPError(origen, codigo, "Backend.max_conn reached", None, None)
        return pd.DataFrame({"id": [1], "name": ["A"]})

    monkeypatch.setattr(conectores.pd, "read_csv", read_csv)
    monkeypatch.setattr(conectores.time, "sleep", esperas.append)
    return llamadas, esperas


def test_reintenta_si_el_servidor_responde_503(monkeypatch):
    llamadas, esperas = _simular_descarga(monkeypatch, 503, fallas=2)
    assert len(leer_csv("https://ejemplo.com/menus.csv")) == 1
    assert len(llamadas) == 3
    assert esperas == [5, 15]


def test_si_el_503_persiste_termina_en_error(monkeypatch):
    llamadas, _ = _simular_descarga(monkeypatch, 503, fallas=99)
    with pytest.raises(HTTPError):
        leer_csv("https://ejemplo.com/menus.csv")
    assert len(llamadas) == 1 + len(conectores.ESPERAS_REINTENTO)


def test_un_404_no_se_reintenta(monkeypatch):
    llamadas, esperas = _simular_descarga(monkeypatch, 404, fallas=99)
    with pytest.raises(HTTPError):
        leer_csv("https://ejemplo.com/no-existe.csv")
    assert len(llamadas) == 1 and esperas == []
