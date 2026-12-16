"""EXTRACT: lectura de restaurantes y menús desde la fuente configurada."""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from .conectores import leer_csv, leer_varias, mapear_columnas, normalizar_encabezados
from .config import Config

log = logging.getLogger(__name__)


def _consolidar(rutas: list[str | Path]) -> pd.DataFrame:
    """Lee varios CSV con la misma estructura y los une con un único concat."""
    partes, columnas_base = [], None
    for ruta in rutas:
        df = normalizar_encabezados(leer_csv(ruta))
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


def _buscar(raiz: Path, subcarpeta: str, prefijos: tuple[str, ...]) -> list[Path]:
    """Acepta la estructura original (subcarpeta con CSV) o archivos sueltos por prefijo."""
    if (raiz / subcarpeta).is_dir():
        return sorted((raiz / subcarpeta).glob("*.csv"))
    return sorted(f for f in raiz.glob("*.csv") if f.name.lower().startswith(prefijos))


def _desde_local(cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    raiz = cfg.carpeta_local
    if not raiz.is_dir():
        raise FileNotFoundError(f"No existe la carpeta '{raiz}'.")
    arch_rest = _buscar(raiz, "restaurants.csv", ("restaurants", "restaurantes"))
    arch_menus = _buscar(raiz, "restaurant-menus.csv", ("restaurant_menus", "restaurant-menus", "menus"))
    if not arch_rest or not arch_menus:
        raise FileNotFoundError(
            f"En '{raiz}' falta "
            + " y ".join(n for n, a in [("restaurants.csv", arch_rest), ("menus*.csv", arch_menus)] if not a)
            + ". Revisa la sección 'Cómo ingresar tus propios datos' del README."
        )
    return _consolidar(arch_rest), _consolidar(arch_menus)


def _desde_url(cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not cfg.url_restaurantes or not cfg.url_menus:
        raise ValueError("Para fuente 'url' define ETL_URL_RESTAURANTES y ETL_URL_MENUS "
                         "(links a CSV, Excel, Parquet, JSON, Google Sheets, Drive, S3…)")
    return leer_varias(cfg.url_restaurantes), leer_varias(cfg.url_menus)


def _desde_db(cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Cualquier base compatible con SQLAlchemy: Postgres, MySQL, SQL Server, SQLite, BigQuery, Snowflake…"""
    if not cfg.db_url:
        raise ValueError("Para fuente 'db' define ETL_DB_URL (cadena de conexión SQLAlchemy)")
    try:
        from sqlalchemy import create_engine, text  # dependencia opcional
    except ImportError:
        raise ValueError("Instala los conectores de base de datos: pip install -r requirements-conectores.txt") from None

    motor = create_engine(cfg.db_url)
    with motor.connect() as con:
        restaurantes = pd.read_sql(text(cfg.sql_restaurantes or f"SELECT * FROM {cfg.tabla_restaurantes}"), con)
        menus = pd.read_sql(text(cfg.sql_menus or f"SELECT * FROM {cfg.tabla_menus}"), con)
    log.info("Leídas %s filas de restaurantes y %s de menús desde %s", f"{len(restaurantes):,}",
             f"{len(menus):,}", motor.url.render_as_string(hide_password=True))
    return restaurantes, menus


# Columnas que la limpieza necesita (el orden no importa, los nombres sí)
COLUMNAS_RESTAURANTES = ["id", "name", "score", "ratings", "category", "price_range", "full_address", "lat", "lng"]
COLUMNAS_MENUS = ["restaurant_id", "category", "name", "price"]


def validar_columnas(df: pd.DataFrame, requeridas: list[str], archivo: str) -> None:
    """Falla con un mensaje claro si faltan columnas obligatorias."""
    df.columns = [str(c).strip() for c in df.columns]
    faltan = [c for c in requeridas if c not in df.columns]
    if faltan:
        raise ValueError(
            f"Al archivo de {archivo} le faltan columnas: {', '.join(faltan)}.\n"
            f"  Columnas encontradas: {', '.join(map(str, df.columns))}\n"
            f"  Columnas obligatorias: {', '.join(requeridas)}\n"
            "  Revisa que la primera fila tenga los encabezados con esos nombres exactos "
            "(en minúsculas, en inglés) y que el separador sea coma."
        )


FUENTES = {"github": _desde_github, "local": _desde_local, "url": _desde_url, "db": _desde_db}


def extraer(cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    if cfg.fuente not in FUENTES:
        raise ValueError(f"Fuente desconocida '{cfg.fuente}'. Opciones: {', '.join(FUENTES)}")
    log.info("EXTRACT desde fuente '%s'", cfg.fuente)
    restaurantes, menus = FUENTES[cfg.fuente](cfg)
    restaurantes = mapear_columnas(restaurantes, "restaurantes")
    menus = mapear_columnas(menus, "menus")
    validar_columnas(restaurantes, COLUMNAS_RESTAURANTES, "restaurantes")
    validar_columnas(menus, COLUMNAS_MENUS, "menús")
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
