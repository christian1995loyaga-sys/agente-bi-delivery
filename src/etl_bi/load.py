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


def cargar(master: pd.DataFrame, cfg: Config) -> None:
    cfg.warehouse.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(cfg.warehouse)) as con:
        con.register("df_master", master)
        con.execute(f"CREATE OR REPLACE TABLE {cfg.tabla_master} AS SELECT * FROM df_master")
        con.execute("""
            CREATE TABLE IF NOT EXISTS ejecuciones (
                ejecutado_en TIMESTAMP, filas BIGINT, restaurantes BIGINT, fuente VARCHAR
            )
        """)
        filas, rest = con.execute(
            f"SELECT COUNT(*), COUNT(DISTINCT restaurante_id) FROM {cfg.tabla_master}"
        ).fetchone()
        con.execute("INSERT INTO ejecuciones VALUES (?, ?, ?, ?)",
                    [datetime.now(timezone.utc), filas, rest, cfg.fuente])
    log.info("LOAD: %s filas / %s restaurantes en %s::%s",
             f"{filas:,}", f"{rest:,}", cfg.warehouse, cfg.tabla_master)


def consultar(cfg: Config, sql: str) -> pd.DataFrame:
    with duckdb.connect(str(cfg.warehouse), read_only=True) as con:
        return con.execute(sql).df()
