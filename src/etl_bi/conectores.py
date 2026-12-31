"""Conectores: leer tablas desde links, almacenamiento en la nube o archivos de varios formatos.

Formatos: CSV, Excel (.xlsx), Parquet y JSON.
Orígenes: rutas locales, http(s), Google Sheets, Google Drive, Dropbox, OneDrive,
s3:// (instala s3fs), gs:// (instala gcsfs) y az:// (instala adlfs).
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError

import pandas as pd

log = logging.getLogger(__name__)

# Fallas pasajeras del servidor o de la red: se reintenta. Un 404 o un 403 fallan de inmediato.
CODIGOS_PASAJEROS = {408, 429, 500, 502, 503, 504}
ESPERAS_REINTENTO = (5, 15, 30, 60)   # segundos antes de cada reintento


def _es_pasajero(exc: Exception) -> bool:
    if isinstance(exc, HTTPError):    # va primero: HTTPError también es URLError
        return exc.code in CODIGOS_PASAJEROS
    return isinstance(exc, (URLError, TimeoutError, ConnectionError, IncompleteRead))


def _con_reintentos(leer, origen, **opciones) -> pd.DataFrame:
    """Llama a leer(origen) y reintenta si la descarga falla por algo pasajero."""
    for espera in ESPERAS_REINTENTO:
        try:
            return leer(origen, **opciones)
        except Exception as exc:
            if not _es_pasajero(exc):
                raise
            log.warning("  descarga interrumpida (%s); reintento en %ss", exc, espera)
            time.sleep(espera)
    return leer(origen, **opciones)


def normalizar_link(url: str) -> str:
    """Convierte links "para compartir" en links de descarga directa."""
    url = url.strip()
    # Google Sheets: .../spreadsheets/d/<id>/edit#gid=<gid>  ->  export CSV
    m = re.search(r"docs\.google\.com/spreadsheets/d/([\w-]+)", url)
    if m and "export" not in url:
        gid = re.search(r"[#&?]gid=(\d+)", url)
        return (f"https://docs.google.com/spreadsheets/d/{m.group(1)}/export?format=csv"
                + (f"&gid={gid.group(1)}" if gid else ""))
    # Google Drive: .../file/d/<id>/view  ->  descarga directa
    m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=)([\w-]+)", url)
    if m:
        return f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    # Dropbox: ?dl=0 -> ?dl=1
    if "dropbox.com" in url:
        return re.sub(r"[?&]dl=0", "", url) + ("&" if "?" in url else "?") + "dl=1"
    # OneDrive / SharePoint: agregar download=1
    if ("1drv.ms" in url or "sharepoint.com" in url) and "download=1" not in url:
        return url + ("&" if "?" in url else "?") + "download=1"
    return url


def leer_csv(origen) -> pd.DataFrame:
    """Lee un CSV tolerando lo que suele producir Excel: separador ';' o tabulación,
    codificación de Windows (cp1252) y BOM. El caso normal (UTF-8 con comas) no cambia."""
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            df = _con_reintentos(pd.read_csv, origen, encoding=encoding)
        except UnicodeDecodeError:
            continue
        except pd.errors.ParserError:
            df = None
        if df is None or (df.shape[1] == 1 and any(c in str(df.columns[0]) for c in ";\t|")):
            sep = next((c for c in ";\t|" if df is None or c in str(df.columns[0])), ";")
            df = _con_reintentos(pd.read_csv, origen, encoding=encoding, sep=sep)
            log.info("  separador detectado: %r", sep)
        if encoding != "utf-8-sig":
            log.info("  codificación detectada: %s", encoding)
        return df
    raise ValueError(f"No se pudo leer {origen}: guárdalo como 'CSV UTF-8' desde Excel.")


def normalizar_encabezados(df: pd.DataFrame) -> pd.DataFrame:
    """'Price Range ' o 'PRICE-RANGE' -> 'price_range'."""
    return df.rename(columns=lambda c: re.sub(r"[\s\-]+", "_", str(c).strip().lstrip("\ufeff")).lower())


def leer_tabla(origen: str) -> pd.DataFrame:
    """Lee una tabla según su extensión (CSV por defecto)."""
    url = normalizar_link(origen)
    base = url.split("?")[0].lower()
    if base.endswith((".xlsx", ".xls")):
        return _con_reintentos(pd.read_excel, url)          # requiere openpyxl
    if base.endswith(".parquet"):
        return _con_reintentos(pd.read_parquet, url)
    if base.endswith((".json", ".jsonl")):
        return _con_reintentos(pd.read_json, url, lines=base.endswith(".jsonl"))
    return leer_csv(url)


def leer_varias(origenes: str) -> pd.DataFrame:
    """Varios links separados por coma o salto de línea; se unen en una sola tabla."""
    lista = [o.strip() for o in re.split(r"\n|,(?=\s*(?:[a-z0-9+]+://|/|\.{1,2}/|~))", origenes) if o.strip()]
    partes = []
    for o in lista:
        df = leer_tabla(o)
        log.info("  %-60s %9s filas", ("…" + o[-59:]) if len(o) > 60 else o, f"{len(df):,}")
        partes.append(df)
    if not partes:
        raise FileNotFoundError("No se indicó ningún link o archivo para leer")
    return pd.concat(partes, ignore_index=True)


def mapear_columnas(df: pd.DataFrame, tabla: str) -> pd.DataFrame:
    """Renombra columnas según ETL_MAPEO_COLUMNAS, para datos con otros nombres.

    Ejemplo: ETL_MAPEO_COLUMNAS='{"restaurantes": {"nombre": "name", "precio": "price_range"},
                                  "menus": {"local_id": "restaurant_id", "precio": "price"}}'
    """
    crudo = os.getenv("ETL_MAPEO_COLUMNAS", "").strip()
    df = normalizar_encabezados(df)
    if not crudo:
        return df
    try:
        mapeo = {normalizar_encabezados(pd.DataFrame(columns=[k])).columns[0]: v
                 for k, v in json.loads(crudo).get(tabla, {}).items()}
    except json.JSONDecodeError as exc:
        raise ValueError(f"ETL_MAPEO_COLUMNAS no es un JSON válido: {exc}") from None
    if mapeo:
        log.info("Mapeo de columnas en %s: %s", tabla, mapeo)
    return df.rename(columns=mapeo)
