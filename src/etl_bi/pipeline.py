"""Orquestador: EXTRACT -> TRANSFORM -> LOAD -> BI -> AGENTE -> REPORTE.

Uso:
    python -m etl_bi.pipeline                       # todo el flujo, datos desde GitHub
    python -m etl_bi.pipeline --fuente local --carpeta data/raw
    python -m etl_bi.pipeline --solo-reporte        # reusa el warehouse ya cargado
    python -m etl_bi.pipeline --sin-agente          # resumen automático, sin Claude
    python -m etl_bi.pipeline --prueba              # datos de prueba pequeños (sample_data/)
"""
from __future__ import annotations

import argparse
import json
import logging
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from . import charts, extract, load, report, transform
from .agent import a_json, generar_resumen
from .config import Config
from .queries import KPIS, PREGUNTAS

log = logging.getLogger("etl_bi")


@contextmanager
def paso(nombre: str):
    inicio = time.perf_counter()
    log.info("▶ %s", nombre)
    yield
    log.info("✔ %s (%.1f s)", nombre, time.perf_counter() - inicio)


def ejecutar_etl(cfg: Config) -> None:
    with paso("EXTRACT"):
        restaurantes, menus = extract.extraer(cfg)
    with paso("TRANSFORM"):
        master = transform.construir_master(restaurantes, menus, cfg.mapa_precios, cfg.min_ratings_consolidado)
    with paso("LOAD"):
        load.cargar(master, cfg, {"restaurantes": len(restaurantes), "platos": len(menus)})


def ejecutar_bi(cfg: Config) -> Path:
    fecha = datetime.now()
    salida = cfg.carpeta_reportes / fecha.strftime("%Y-%m-%d")
    salida.mkdir(parents=True, exist_ok=True)

    ejecucion = load.ultima_ejecucion(cfg)
    log.info("Datos usados: %s (%s restaurantes y %s platos leídos)", ejecucion["datos"],
             f"{ejecucion['restaurantes_leidos']:,}", f"{ejecucion['platos_leidos']:,}")

    with paso("BI: consultas"):
        kpis = load.consultar(cfg, KPIS)
        resultados = {c: load.consultar(cfg, sql) for c, (_, _, sql) in PREGUNTAS.items()}
        for c, df in resultados.items():
            df.to_csv(salida / f"{c}.csv", index=False)

    with paso("BI: gráficos"):
        graficos = {c: charts.GRAFICOS[c](resultados[c], salida / f"{c}.png") for c in PREGUNTAS}

    with paso("AGENTE: resumen ejecutivo"):
        resumen = generar_resumen(cfg, resultados, kpis)
        (salida / "resumen.json").write_text(a_json(resumen), encoding="utf-8")
        report.guardar_markdown(resumen, salida / "resumen.md", ejecucion)

    with paso("REPORTE"):
        datos = {
            "generado_en": fecha.isoformat(timespec="seconds"),
            "ejecucion": {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in ejecucion.items()},
            "kpis": json.loads(kpis.to_json(orient="records"))[0],
            "preguntas": {c: {"titulo": PREGUNTAS[c][0], "pregunta": PREGUNTAS[c][1],
                              "filas": json.loads(df.to_json(orient="records", force_ascii=False))}
                          for c, df in resultados.items()},
            "resumen": resumen,
        }
        (salida / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2, default=str),
                                           encoding="utf-8")
        ruta = salida / "reporte.html"
        ruta.write_text(report.construir_html(resumen, kpis, resultados, graficos, fecha, ejecucion),
                        encoding="utf-8")
    log.info("Reporte listo: %s", ruta)
    return ruta


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Pipeline ETL + reporte BI con agente Claude")
    p.add_argument("--fuente", choices=["github", "local", "url", "db"])
    p.add_argument("--carpeta", help="Carpeta con restaurants.csv/ y restaurant-menus.csv/ (fuente local)")
    p.add_argument("--db-url", help="Cadena de conexión SQLAlchemy (fuente db)")
    p.add_argument("--url-restaurantes", help="Link(s) a la tabla de restaurantes (fuente url)")
    p.add_argument("--url-menus", help="Link(s) a la tabla de menús (fuente url)")
    p.add_argument("--prueba", action="store_true",
                   help="Usa los datos de prueba incluidos en sample_data/ (no necesita internet)")
    p.add_argument("--propios", action="store_true",
                   help="Usa tus propios CSV de la carpeta mis_datos/ (ver README)")
    p.add_argument("--solo-reporte", action="store_true", help="No re-ejecuta el ETL")
    p.add_argument("--sin-agente", action="store_true", help="No usa Claude; resumen automático")
    p.add_argument("-v", "--verbose", action="store_true")
    a = p.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    cfg = Config()
    if a.prueba:
        cfg.fuente, cfg.carpeta_local = "local", Path("sample_data")
    if a.propios:
        cfg.fuente, cfg.carpeta_local = "local", Path("mis_datos")
    if a.fuente:
        cfg.fuente = a.fuente
    if a.carpeta:
        cfg.carpeta_local = Path(a.carpeta)
    if a.db_url:
        cfg.db_url = a.db_url
    if a.url_restaurantes:
        cfg.url_restaurantes = a.url_restaurantes
    if a.url_menus:
        cfg.url_menus = a.url_menus
    if a.sin_agente:
        cfg.usar_agente = False

    try:
        if not a.solo_reporte:
            ejecutar_etl(cfg)
        ejecutar_bi(cfg)
    except (FileNotFoundError, ValueError) as exc:
        log.error("No se pudo completar el pipeline:\n%s", exc)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
