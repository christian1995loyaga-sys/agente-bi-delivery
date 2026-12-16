"""Configuración central del pipeline.

Todo se puede sobrescribir con variables de entorno o argumentos de la CLI,
para que el mismo código corra en local, en GitHub Actions o en un servidor.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# Repositorio público de la tarea: se usa SOLO para leer los CSV (nunca se modifica).
REPO_DATOS_DEFAULT = "christian1995loyaga-sys/loyaga-proyecto-etl-delivery"


@dataclass
class Config:
    # Fuente de datos: "github" (URLs raw), "local" (carpeta) o "db" (base de datos SQL)
    fuente: str = os.getenv("ETL_FUENTE", "github")
    repo_datos: str = os.getenv("ETL_REPO_DATOS", REPO_DATOS_DEFAULT)
    rama_datos: str = os.getenv("ETL_RAMA_DATOS", "main")
    carpeta_local: Path = Path(os.getenv("ETL_CARPETA_LOCAL", "data/raw"))
    # Cadena de conexión SQLAlchemy, p. ej. postgresql+psycopg://user:pass@host/db
    db_url: str | None = os.getenv("ETL_DB_URL")
    tabla_restaurantes: str = os.getenv("ETL_TABLA_RESTAURANTES", "restaurants")
    tabla_menus: str = os.getenv("ETL_TABLA_MENUS", "restaurant_menus")
    # Consultas SQL opcionales (para tablas con otros nombres o columnas: usa alias AS)
    sql_restaurantes: str | None = os.getenv("ETL_SQL_RESTAURANTES") or None
    sql_menus: str | None = os.getenv("ETL_SQL_MENUS") or None
    # Fuente "url": uno o varios links (separados por coma) a CSV, Excel, Parquet o JSON
    url_restaurantes: str | None = os.getenv("ETL_URL_RESTAURANTES") or None
    url_menus: str | None = os.getenv("ETL_URL_MENUS") or None
    num_partes_menus: int = int(os.getenv("ETL_NUM_PARTES_MENUS", "10"))

    # Reglas de negocio (las mismas del trabajo manual)
    min_ratings_consolidado: int = int(os.getenv("ETL_MIN_RATINGS", "100"))

    # Salidas
    warehouse: Path = Path(os.getenv("ETL_WAREHOUSE", "data/warehouse.duckdb"))
    tabla_master: str = "master_food_data"
    carpeta_reportes: Path = Path(os.getenv("ETL_CARPETA_REPORTES", "reportes"))

    # Agente con Claude
    usar_agente: bool = os.getenv("ETL_USAR_AGENTE", "auto") != "no"
    modelo_claude: str = os.getenv("ETL_MODELO_CLAUDE", "claude-opus-5-5")
    max_pasos_agente: int = int(os.getenv("ETL_MAX_PASOS_AGENTE", "12"))

    mapa_precios: dict[str, str] = field(default_factory=lambda: {
        "$": "Económico",
        "$$": "Moderadamente caro",
        "$$$": "Caro",
        "$$$$": "Muy caro",
    })

    @property
    def etiqueta_datos(self) -> str:
        """Nombre legible de los datos usados: PRUEBA, COMPLETOS o la fuente."""
        if self.fuente == "local" and self.carpeta_local.name == "sample_data":
            return "PRUEBA"
        if self.fuente == "local" and self.carpeta_local.name == "mis_datos":
            return "PROPIOS"
        if self.fuente == "github":
            return "COMPLETOS"
        if self.fuente == "url":
            return "LINKS"
        if self.fuente == "db":
            return "BASE DE DATOS"
        return f"{self.fuente.upper()} ({self.carpeta_local if self.fuente == 'local' else 'base de datos'})"

    @property
    def url_base_github(self) -> str:
        return f"https://raw.githubusercontent.com/{self.repo_datos}/{self.rama_datos}"
