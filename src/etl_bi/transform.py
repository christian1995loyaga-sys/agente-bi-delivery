"""TRANSFORM: las mismas reglas del trabajo manual, como funciones puras y testeables."""
from __future__ import annotations

import logging

import pandas as pd

log = logging.getLogger(__name__)

COLUMNAS_RESTAURANTE = [
    "restaurante_id", "nombre_restaurante", "score", "ratings", "category",
    "rango_de_precios", "calle", "ciudad", "estado_zip", "lat", "lng",
]


def a_numero(serie: pd.Series) -> pd.Series:
    """Convierte texto a número aceptando '$12.50', '12,50', 'USD 8', '1,299.00' o '1.299,00'."""
    if pd.api.types.is_numeric_dtype(serie):
        return serie
    t = (serie.astype("string").str.replace(r"(?i)usd|us\$|\$|\s", "", regex=True).str.strip())
    ambos = t.str.contains(",", na=False) & t.str.contains(r"\.", na=False)
    coma_decimal = ambos & (t.str.rfind(",") > t.str.rfind("."))
    t = t.mask(ambos & ~coma_decimal, t.str.replace(",", "", regex=False))          # 1,299.00
    t = t.mask(coma_decimal, t.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))  # 1.299,00
    t = t.str.replace(",", ".", regex=False)                                         # 12,50
    return pd.to_numeric(t, errors="coerce")


def normalizar_tipos(restaurantes: pd.DataFrame, menus: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Números con coma decimal o símbolos, ids como texto o número, duplicados y filas vacías."""
    restaurantes = restaurantes.dropna(how="all").copy()
    menus = menus.dropna(how="all").copy()
    for col in ("score", "ratings", "lat", "lng"):
        restaurantes[col] = a_numero(restaurantes[col])
    for df, col in ((restaurantes, "id"), (menus, "restaurant_id")):
        ids = df[col].astype("string").str.strip().str.replace(r"\.0$", "", regex=True)
        df[col] = pd.to_numeric(ids, errors="coerce").astype("Int64") if ids.str.fullmatch(r"\d+").all() else ids
    if restaurantes["id"].dtype != menus["restaurant_id"].dtype:
        restaurantes["id"] = restaurantes["id"].astype("string")
        menus["restaurant_id"] = menus["restaurant_id"].astype("string")
    duplicados = restaurantes["id"].duplicated().sum()
    if duplicados:
        log.info("Restaurantes duplicados eliminados: %s", f"{duplicados:,}")
        restaurantes = restaurantes.drop_duplicates("id")
    return restaurantes, menus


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
    df["price"] = a_numero(df["price"])
    validos = df["price"].notnull() & (df["price"] > 0)
    log.info("Precios inválidos eliminados: %s", f"{(~validos).sum():,}")
    return df[validos].drop(columns=["descripcion"], errors="ignore")


def construir_master(restaurantes: pd.DataFrame, menus: pd.DataFrame,
                     mapa_precios: dict[str, str], min_ratings: int) -> pd.DataFrame:
    """Ejecuta todas las transformaciones y devuelve la tabla maestra (una fila por plato)."""
    restaurantes, menus = normalizar_tipos(restaurantes, menus)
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
