"""EXTRACT: lectura de restaurantes y menús desde la fuente configurada."""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from .config import Config

log = logging.getLogger(__name__)


def _consolidar(rutas: list[str | Path]) -> pd.DataFrame:
    """Lee varios CSV con la misma estructura y los une con un único concat."""
    partes, columnas_base = [], None
    for ruta in rutas:
        df = pd.read_csv(ruta)
        if columnas_base is None:
            columnas_base = list(df.columns)
        elif list(df.columns) != columnas_base:
            log.warning("Omitido por estructura distinta: %s", ruta)
            continue
        log.info("  %-40s %9s filas", Path(str(ruta)).name, f"{len(df):,}")
        partes.append(df)
    if not partes:
        raise FileNotFoundError("No se encontró ningún CSV para leer")
    return pd.concat(partes, ignore_index=True)


def _desde_github(cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    base = cfg.url_base_github
    restaurantes = _consolidar([f"{base}/restaurants.csv/restaurants.csv"])
    menus = _consolidar([
        f"{base}/restaurant-menus.csv/restaurant_menus_parte_{n}.csv"
        for n in range(1, cfg.num_partes_menus + 1)
    ])
    return restaurantes, menus


def _desde_local(cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    raiz = cfg.carpeta_local
    restaurantes = _consolidar(sorted((raiz / "restaurants.csv").glob("*.csv")))
    menus = _consolidar(sorted((raiz / "restaurant-menus.csv").glob("*.csv")))
    return restaurantes, menus


def _desde_db(cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not cfg.db_url:
        raise ValueError("Para fuente 'db' define ETL_DB_URL (cadena de conexión SQLAlchemy)")
    from sqlalchemy import create_engine  # dependencia opcional

    motor = create_engine(cfg.db_url)
    with motor.connect() as con:
        restaurantes = pd.read_sql_table(cfg.tabla_restaurantes, con)
        menus = pd.read_sql_table(cfg.tabla_menus, con)
    log.info("Leídas tablas %s y %s desde la base de datos", cfg.tabla_restaurantes, cfg.tabla_menus)
    return restaurantes, menus


FUENTES = {"github": _desde_github, "local": _desde_local, "db": _desde_db}


def extraer(cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    if cfg.fuente not in FUENTES:
        raise ValueError(f"Fuente desconocida '{cfg.fuente}'. Opciones: {', '.join(FUENTES)}")
    log.info("EXTRACT desde fuente '%s'", cfg.fuente)
    restaurantes, menus = FUENTES[cfg.fuente](cfg)
    log.info("restaurantes: %s filas | menús: %s filas", f"{len(restaurantes):,}", f"{len(menus):,}")
    return restaurantes, menus


def perfilar(df: pd.DataFrame) -> pd.DataFrame:
    """Tipo de dato, nulos y valores únicos por columna (data profiling)."""
    return pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "nulos": df.isnull().sum(),
        "pct_nulos": (df.isnull().mean() * 100).round(2),
        "valores_unicos": df.nunique(),
    })
