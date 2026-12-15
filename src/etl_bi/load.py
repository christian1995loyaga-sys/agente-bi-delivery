"""LOAD: publica la tabla maestra en un warehouse DuckDB (archivo local, sin servidor).

DuckDB reemplaza a Unity Catalog para que el pipeline corra en cualquier lado.
Si más adelante quieren volver a Databricks o a Postgres, solo cambia esta capa.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import duckdb
import pandas as pd

from .config import Config

log = logging.getLogger(__name__)


def cargar(master: pd.DataFrame, cfg: Config, filas_fuente: dict[str, int]) -> None:
    cfg.warehouse.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(cfg.warehouse)) as con:
        con.register("df_master", master)
        con.execute(f"CREATE OR REPLACE TABLE {cfg.tabla_master} AS SELECT * FROM df_master")
        con.execute("""
            CREATE TABLE IF NOT EXISTS historial_ejecuciones (
                ejecutado_en TIMESTAMP, datos VARCHAR, restaurantes_leidos BIGINT, platos_leidos BIGINT,
                filas_master BIGINT, restaurantes_master BIGINT
            )
        """)
        filas, rest = con.execute(
            f"SELECT COUNT(*), COUNT(DISTINCT restaurante_id) FROM {cfg.tabla_master}"
        ).fetchone()
        con.execute("INSERT INTO historial_ejecuciones VALUES (?, ?, ?, ?, ?, ?)",
                    [datetime.now(timezone.utc), cfg.etiqueta_datos, filas_fuente["restaurantes"],
                     filas_fuente["platos"], filas, rest])
    log.info("LOAD: %s filas / %s restaurantes en %s::%s",
             f"{filas:,}", f"{rest:,}", cfg.warehouse, cfg.tabla_master)


def ultima_ejecucion(cfg: Config) -> dict:
    """Datos de la última carga: qué datos se usaron y cuántas filas se leyeron."""
    df = consultar(cfg, "SELECT * FROM historial_ejecuciones ORDER BY ejecutado_en DESC LIMIT 1")
    return df.iloc[0].to_dict()


def consultar(cfg: Config, sql: str) -> pd.DataFrame:
    with duckdb.connect(str(cfg.warehouse), read_only=True) as con:
        return con.execute(sql).df()
