"""TRANSFORM: las mismas reglas del trabajo manual, como funciones puras y testeables."""
from __future__ import annotations

import logging

import pandas as pd

log = logging.getLogger(__name__)

COLUMNAS_RESTAURANTE = [
    "restaurante_id", "nombre_restaurante", "score", "ratings", "category",
    "rango_de_precios", "calle", "ciudad", "estado_zip", "lat", "lng",
]


def renombrar(restaurantes: pd.DataFrame, menus: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    restaurantes = restaurantes.rename(columns={
        "id": "restaurante_id",
        "name": "nombre_restaurante",
        "price_range": "rango_de_precios",
        "full_address": "direccion_completa",
        "zip_code": "codigo_postal",
    })
    menus = menus.rename(columns={
        "restaurant_id": "restaurante_id",
        "category": "categoria_plato",
        "name": "nombre_plato",
        "description": "descripcion",
    })
    return restaurantes, menus


def mapear_precios(restaurantes: pd.DataFrame, mapa: dict[str, str]) -> pd.DataFrame:
    df = restaurantes.copy()
    df["rango_de_precios"] = (
        df["rango_de_precios"].astype("string").str.strip().map(mapa).fillna("Sin información")
    )
    return df


def separar_direccion(restaurantes: pd.DataFrame) -> pd.DataFrame:
    """El final de la dirección siempre es 'ciudad, estado, zip': se lee desde el final."""
    df = restaurantes.copy()
    lista = df["direccion_completa"].astype("string").str.split(",")
    df["calle"] = lista.str[:-3].str.join(",").str.strip()
    df["ciudad"] = lista.str[-3].str.strip()
    df["estado_zip"] = lista.str[-2:].str.join(",").str.strip()
    incompletas = (lista.str.len() < 4).sum()
    if incompletas:
        log.warning("%s direcciones no tienen el formato 'calle, ciudad, estado, zip': "
                    "su ciudad puede quedar vacía o mal leída", f"{incompletas:,}")
    return df


def filtrar_calidad(restaurantes: pd.DataFrame) -> pd.DataFrame:
    df = restaurantes[restaurantes["score"].notnull() & (restaurantes["score"] != 0)].copy()
    df["category"] = df["category"].astype("string").str.lower().str.strip()
    log.info("Filtro de calidad: %s restaurantes eliminados", f"{len(restaurantes) - len(df):,}")
    return df


def limpiar_precio_menu(menus: pd.DataFrame) -> pd.DataFrame:
    df = menus.copy()
    df["price"] = pd.to_numeric(
        df["price"].astype("string")
        .str.replace("USD", "", regex=False)
        .str.replace(",", ".", regex=False)
        .str.strip(),
        errors="coerce",
    )
    validos = df["price"].notnull() & (df["price"] > 0)
    log.info("Precios inválidos eliminados: %s", f"{(~validos).sum():,}")
    return df[validos].drop(columns=["descripcion"], errors="ignore")


def construir_master(restaurantes: pd.DataFrame, menus: pd.DataFrame,
                     mapa_precios: dict[str, str], min_ratings: int) -> pd.DataFrame:
    """Ejecuta todas las transformaciones y devuelve la tabla maestra (una fila por plato)."""
    restaurantes, menus = renombrar(restaurantes, menus)
    restaurantes = mapear_precios(restaurantes, mapa_precios)
    restaurantes = separar_direccion(restaurantes)
    restaurantes = filtrar_calidad(restaurantes)
    menus = limpiar_precio_menu(menus)

    consolidados = restaurantes[restaurantes["ratings"] > min_ratings][COLUMNAS_RESTAURANTE]
    log.info("Restaurantes consolidados (ratings > %d): %s", min_ratings, f"{len(consolidados):,}")

    master = consolidados.merge(menus, on="restaurante_id", how="inner")
    if master.empty:
        raise ValueError(
            f"Después de la limpieza no quedó ningún dato. Se necesitan restaurantes con score, con más de "
            f"{min_ratings} calificaciones (ratings) y con platos de precio válido cuyo restaurant_id "
            "coincida con el id del restaurante."
        )
    log.info("Tabla maestra: %s filas, %s restaurantes con menú",
             f"{len(master):,}", f"{master['restaurante_id'].nunique():,}")
    return master
