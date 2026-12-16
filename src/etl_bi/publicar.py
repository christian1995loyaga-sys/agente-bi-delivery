"""Publica el reporte como sitio web estático (GitHub Pages) con historial y API JSON.

Estructura del sitio:
    index.html                 -> último reporte (enlace fijo para gerencia)
    historial.html             -> lista de todos los reportes publicados
    reportes/<id>/...          -> cada reporte con sus gráficos, CSV y JSON
    api/latest.json            -> datos del último reporte (para otras apps)
    api/historial.json         -> índice de reportes

Uso:
    python -m etl_bi.publicar --reporte salida/2026-12-16 --sitio site --id 2026-12-16_1305_prueba
"""
from __future__ import annotations

import argparse
import html
import json
import shutil
from pathlib import Path

BARRA = """<div style="background:#191919;color:#fff;font:14px -apple-system,Segoe UI,Roboto,sans-serif;
padding:10px 24px;display:flex;gap:20px;align-items:center;flex-wrap:wrap">
<b>Agente BI · Food Delivery</b>
<a style="color:#9cc3f5" href="{base}historial.html">Historial de reportes</a>
<a style="color:#9cc3f5" href="{base}api/latest.json">API JSON</a>
<a style="color:#9cc3f5" href="{repo}">Código en GitHub</a>
</div>"""


def _con_barra(html_reporte: str, base: str, repo: str) -> str:
    return html_reporte.replace("<body>", "<body>" + BARRA.format(base=base, repo=repo), 1)


def _entrada(id_: str, carpeta: Path) -> dict:
    datos = json.loads((carpeta / "datos.json").read_text(encoding="utf-8"))
    ej = datos["ejecucion"]
    return {
        "id": id_,
        "generado_en": datos["generado_en"],
        "datos": ej.get("datos"),
        "restaurantes_leidos": ej.get("restaurantes_leidos"),
        "restaurantes_consolidados": ej.get("restaurantes_master"),
        "titular": datos["resumen"]["titular"],
        "generado_por": datos["resumen"]["generado_por"],
        "url": f"reportes/{id_}/reporte.html",
        "json": f"reportes/{id_}/datos.json",
    }


def _pagina_historial(entradas: list[dict], repo: str) -> str:
    e = html.escape
    filas = "".join(
        f"<tr><td>{e(x['generado_en'].replace('T', ' '))}</td><td><span class='tag {e(str(x['datos']).lower())}'>"
        f"{e(str(x['datos']))}</span></td><td>{x['restaurantes_consolidados'] or ''}</td>"
        f"<td><a href='{e(x['url'])}'>{e(x['titular'])}</a></td><td><a href='{e(x['json'])}'>JSON</a></td></tr>"
        for x in entradas
    )
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Historial de reportes · Agente BI</title>
<style>body{{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#f6f6f4;color:#191919}}
main{{max-width:1080px;margin:0 auto;padding:32px 24px}} table{{width:100%;border-collapse:collapse;background:#fff}}
td,th{{padding:10px 12px;border-bottom:1px solid #e6e6e6;text-align:left;font-size:14px;vertical-align:top}}
th{{color:#666;font-weight:600}} a{{color:#1d63b8}} .tag{{font-size:12px;padding:2px 8px;border-radius:10px;background:#e8f1fc}}
.tag.prueba{{background:#fff4d6}}</style></head><body>
{BARRA.format(base="", repo=repo)}
<main><h1>Historial de reportes</h1><p>{len(entradas)} reportes publicados automáticamente. El más reciente está en la
<a href="index.html">página principal</a>.</p>
<table><tr><th>Fecha</th><th>Datos</th><th>Restaurantes</th><th>Titular</th><th>Datos</th></tr>{filas}</table>
</main></body></html>"""


def publicar(reporte: Path, sitio: Path, id_: str, repo: str, max_reportes: int = 100) -> None:
    destino = sitio / "reportes" / id_
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(reporte, destino)
    (destino / "reporte.html").write_text(
        _con_barra((reporte / "reporte.html").read_text(encoding="utf-8"), "../../", repo), encoding="utf-8")

    # Índice: el más reciente primero; se conservan los últimos `max_reportes`
    carpetas = sorted((p for p in (sitio / "reportes").iterdir() if (p / "datos.json").exists()),
                      key=lambda p: json.loads((p / "datos.json").read_text(encoding="utf-8"))["generado_en"],
                      reverse=True)
    for vieja in carpetas[max_reportes:]:
        shutil.rmtree(vieja)
    entradas = [_entrada(p.name, p) for p in carpetas[:max_reportes]]

    # Página principal = último reporte. Las imágenes van embebidas, así que el HTML funciona en cualquier ruta.
    (sitio / "index.html").write_text(
        _con_barra((reporte / "reporte.html").read_text(encoding="utf-8"), "", repo), encoding="utf-8")
    (sitio / "historial.html").write_text(_pagina_historial(entradas, repo), encoding="utf-8")
    api = sitio / "api"
    api.mkdir(exist_ok=True)
    shutil.copy(reporte / "datos.json", api / "latest.json")
    (api / "historial.json").write_text(json.dumps(entradas, ensure_ascii=False, indent=2), encoding="utf-8")
    (sitio / ".nojekyll").write_text("", encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Publica un reporte en el sitio estático")
    p.add_argument("--reporte", required=True, type=Path, help="Carpeta del reporte generado")
    p.add_argument("--sitio", required=True, type=Path, help="Carpeta del sitio (p. ej. checkout de gh-pages)")
    p.add_argument("--id", required=True, help="Identificador único del reporte")
    p.add_argument("--repo", default="https://github.com/christian1995loyaga-sys/agente-bi-delivery")
    a = p.parse_args(argv)
    a.sitio.mkdir(parents=True, exist_ok=True)
    publicar(a.reporte, a.sitio, a.id, a.repo)
    print(f"Publicado {a.id} en {a.sitio}")


if __name__ == "__main__":
    main()
