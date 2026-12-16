"""Reporte HTML autocontenido (imágenes embebidas) listo para enviar o presentar."""
from __future__ import annotations

import base64
import html
from datetime import datetime
from pathlib import Path

import pandas as pd

from .queries import PREGUNTAS

CSS = """
.agente{margin:12px 0;padding:10px 14px;border-radius:8px;background:#eef6ee;border:1px solid #b7dbb7;font-size:14px}
.agente.auto{background:#f4f4f4;border-color:#ddd}
body{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#191919;background:#f6f6f4;margin:0}
main{max-width:980px;margin:0 auto;padding:40px 24px 64px}
h1{font-size:28px;margin:0 0 4px} h2{font-size:20px;margin:40px 0 8px}
.meta{color:#666;font-size:13px;margin-bottom:24px}
.datos{padding:12px 16px;border-radius:6px;margin-bottom:16px;font-size:14px;line-height:1.5}
.datos.prueba{background:#fff4d6;border:1px solid #f2a600} .datos.completos{background:#e8f1fc;border:1px solid #257de0}
.titular{font-size:19px;line-height:1.45;background:#fff;border-left:4px solid #257de0;padding:16px 20px;border-radius:6px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:24px 0}
.kpi{background:#fff;border-radius:8px;padding:14px 16px}
.kpi b{display:block;font-size:24px} .kpi span{color:#666;font-size:13px}
.card{background:#fff;border-radius:8px;padding:20px;margin:16px 0}
.card h3{margin:0 0 4px;font-size:16px} .card .q{color:#666;font-size:13px;margin-bottom:12px}
.card img{width:100%;height:auto;border-radius:4px}
.card p{line-height:1.5}
details{margin-top:8px;font-size:13px;color:#444} table{border-collapse:collapse;margin-top:8px}
td,th{border-bottom:1px solid #e6e6e6;padding:4px 10px;text-align:left}
ul{line-height:1.6} code{font-size:12px;white-space:pre-wrap}
footer{color:#888;font-size:12px;margin-top:48px}
"""


def _texto_datos(ej: dict) -> str:
    return (f"Datos usados: {ej['datos']} · leídos {int(ej['restaurantes_leidos']):,} restaurantes y "
            f"{int(ej['platos_leidos']):,} platos · tras la limpieza quedan {int(ej['restaurantes_master']):,} "
            f"restaurantes consolidados con {int(ej['filas_master']):,} platos")


def _banner_datos(ej: dict) -> str:
    clase = "prueba" if ej["datos"] == "PRUEBA" else "completos"  # propios usa el estilo azul
    aviso = (" <b>Son datos de prueba: las cifras no representan el mercado real.</b>"
             if clase == "prueba" else "")
    return f'<div class="datos {clase}">{html.escape(_texto_datos(ej))}.{aviso}</div>'


def _caja_agente(resumen: dict) -> str:
    """Indica quién redactó el resumen, para que se pueda verificar si actuó la IA."""
    n = len(resumen.get("consultas_del_agente", []))
    if resumen["generado_por"].startswith("Agente IA"):
        extra = (f" Hizo {n} consulta{'s' if n != 1 else ''} SQL propia{'s' if n != 1 else ''} a los datos "
                 "(listadas al final del reporte)." if n else " Redactó el resumen sin consultas adicionales.")
        return f'<div class="agente">🤖 <b>Resumen redactado por {html.escape(resumen["generado_por"])}.</b>{extra}</div>'
    if "no respondió" in resumen["generado_por"]:
        return ('<div class="agente auto">⚠️ <b>La IA no respondió en esta ejecución</b> (revisa la clave o el '
                'límite gratuito en el log de Actions); se usó el resumen automático.</div>')
    return ('<div class="agente auto">📋 <b>Resumen automático (sin IA).</b> Para que lo redacte un agente de IA, '
            'agrega el secreto gratuito <code>GEMINI_API_KEY</code> (ver README).</div>')


def _pie(ej: dict) -> str:
    if ej["datos"] in ("COMPLETOS", "PRUEBA"):
        fuente = "dataset público Uber Eats USA Restaurants &amp; Menus (Kaggle)"
    else:
        fuente = f"datos del usuario ({html.escape(str(ej['datos']).lower())})"
    return (f"Fuente: {fuente}. Restaurantes consolidados = con suficientes calificaciones. "
            "Generado con <a href='https://github.com/christian1995loyaga-sys/agente-bi-delivery'>agente-bi-delivery</a>.")


def _img(ruta: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(ruta.read_bytes()).decode()


def _fmt(n: float, dec: int = 0) -> str:
    return f"{n:,.{dec}f}"


def construir_html(resumen: dict, kpis: pd.DataFrame, resultados: dict[str, pd.DataFrame],
                   graficos: dict[str, Path], fecha: datetime, ejecucion: dict) -> str:
    e = html.escape
    k = kpis.iloc[0]
    hallazgos = {h["pregunta"]: h for h in resumen["hallazgos"]}

    tarjetas = []
    for clave, (titulo, pregunta, _) in PREGUNTAS.items():
        h = hallazgos.get(clave, {"titulo": titulo, "conclusion": ""})
        tarjetas.append(f"""
        <div class="card">
          <h3>{e(h['titulo'])}</h3><div class="q">{e(pregunta)}</div>
          <img src="{_img(graficos[clave])}" alt="{e(titulo)}">
          <p><b>Conclusión:</b> {e(h['conclusion'])}</p>
          <details><summary>Ver datos</summary>{resultados[clave].to_html(index=False, border=0)}</details>
        </div>""")

    extras = "".join(f"<li><b>{e(h['titulo'])}:</b> {e(h['conclusion'])}</li>"
                     for h in resumen["hallazgos"] if h["pregunta"] not in PREGUNTAS)
    consultas = "".join(f"<li>{e(c['motivo'])}<br><code>{e(c['sql'])}</code></li>"
                        for c in resumen.get("consultas_del_agente", []))

    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reporte BI · Food Delivery · {fecha:%Y-%m-%d}</title><style>{CSS}</style></head>
<body><main>
<h1>Inteligencia de mercado · Food Delivery USA</h1>
<div class="meta">Generado automáticamente el {fecha:%d/%m/%Y %H:%M} · {e(resumen['generado_por'])}</div>
{_banner_datos(ejecucion)}
<div class="titular">{e(resumen['titular'])}</div>
{_caja_agente(resumen)}
<div class="kpis">
  <div class="kpi"><b>{_fmt(k['restaurantes'])}</b><span>restaurantes consolidados</span></div>
  <div class="kpi"><b>{_fmt(k['platos'])}</b><span>platos analizados</span></div>
  <div class="kpi"><b>{_fmt(k['ciudades'])}</b><span>ciudades</span></div>
  <div class="kpi"><b>${k['precio_promedio_plato']:.2f}</b><span>precio promedio por plato</span></div>
  <div class="kpi"><b>{k['score_promedio']:.2f} ★</b><span>calificación promedio</span></div>
</div>
<h2>Recomendaciones</h2><ul>{''.join(f'<li>{e(r)}</li>' for r in resumen['recomendaciones'])}</ul>
<h2>Hallazgos</h2>{''.join(tarjetas)}
{f'<h2>Hallazgos adicionales</h2><ul>{extras}</ul>' if extras else ''}
<h2>Limitaciones</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in resumen['limitaciones'])}</ul>
{f'<h2>Consultas que hizo el agente</h2><ul>{consultas}</ul>' if consultas else ''}
<footer>{_pie(ejecucion)}</footer>
</main></body></html>"""


def guardar_markdown(resumen: dict, ruta: Path, ejecucion: dict) -> None:
    lineas = [f"> **{_texto_datos(ejecucion)}**", "",
              f"# {resumen['titular']}", "", f"_{resumen['generado_por']}_", "", "## Hallazgos"]
    lineas += [f"- **{h['titulo']}:** {h['conclusion']}" for h in resumen["hallazgos"]]
    lineas += ["", "## Recomendaciones"] + [f"- {r}" for r in resumen["recomendaciones"]]
    lineas += ["", "## Limitaciones"] + [f"- {x}" for x in resumen["limitaciones"]]
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
