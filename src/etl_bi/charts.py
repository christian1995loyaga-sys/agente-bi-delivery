"""Gráficos estáticos (PNG) para el reporte de gerencia.

Estilo sobrio: un solo color por gráfico, ejes y grilla discretos y etiquetas
directas solo donde aportan. El texto siempre va en grises, nunca en el color
de la serie.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

AZUL = "#257de0"
GRIS_MARCA = "#c4c4c4"
TEXTO = "#191919"
TEXTO_2 = "#666666"
GRILLA = "#e6e6e6"

ORDEN_PRECIOS = ["Económico", "Moderadamente caro", "Caro", "Muy caro", "Sin información"]


def _estilo(ax, titulo: str, subtitulo: str | None = None) -> None:
    ax.set_title(titulo, loc="left", fontsize=14, fontweight="bold", color=TEXTO, pad=22 if subtitulo else 10)
    if subtitulo:
        ax.text(0, 1.02, subtitulo, transform=ax.transAxes, fontsize=10, color=TEXTO_2)
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_color(GRILLA)
    ax.tick_params(colors=TEXTO_2, length=0)
    ax.set_axisbelow(True)


def _guardar(fig, ruta: Path) -> Path:
    fig.tight_layout()
    fig.savefig(ruta, dpi=150, facecolor="white")
    plt.close(fig)
    return ruta


def grafico_p1(df: pd.DataFrame, ruta: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4.6))
    barras = ax.barh(df["ciudad"], df["cantidad_restaurantes"], height=0.55, color=AZUL)
    ax.invert_yaxis()
    ax.bar_label(barras, fmt="%d", padding=4, color=TEXTO, fontsize=11)
    ax.set_xlim(0, df["cantidad_restaurantes"].max() * 1.12)
    ax.xaxis.grid(True, color=GRILLA)
    ax.set_xticks([])
    _estilo(ax, f"Top {len(df)} ciudades con más restaurantes consolidados",
            "Restaurantes con suficientes calificaciones (mínimo configurable, por defecto más de 100)")
    ax.tick_params(axis="y", labelsize=11, labelcolor=TEXTO)
    return _guardar(fig, ruta)


def grafico_p2(df: pd.DataFrame, ruta: Path) -> Path:
    d = df.set_index("rango_de_precios").reindex([o for o in ORDEN_PRECIOS if o in set(df["rango_de_precios"])])
    colores = [GRIS_MARCA if i == "Sin información" else AZUL for i in d.index]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    barras = ax.barh(d.index, d["porcentaje"], height=0.55, color=colores)
    ax.invert_yaxis()
    etiquetas = [f"{p:.1f}%  ({int(n):,})" for p, n in zip(d["porcentaje"], d["cantidad_restaurantes"])]
    ax.bar_label(barras, labels=etiquetas, padding=4, color=TEXTO, fontsize=11)
    ax.set_xlim(0, d["porcentaje"].max() * 1.3)
    ax.set_xticks([])
    _estilo(ax, "Distribución de restaurantes por rango de precios",
            f"% de {int(d['cantidad_restaurantes'].sum()):,} restaurantes consolidados (cantidad entre paréntesis)")
    ax.tick_params(axis="y", labelsize=11, labelcolor=TEXTO)
    return _guardar(fig, ruta)


def grafico_p3(df: pd.DataFrame, ruta: Path) -> Path:
    d = df.sort_values("precio_promedio_plato", ascending=False).reset_index(drop=True)
    base = d["precio_promedio_plato"].min()
    ciudad_base = d.loc[d["precio_promedio_plato"].idxmin(), "ciudad"]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    barras = ax.bar(d["ciudad"], d["precio_promedio_plato"], width=0.5, color=AZUL)
    for barra, precio, rest in zip(barras, d["precio_promedio_plato"], d["cantidad_restaurantes"]):
        dif = (precio / base - 1) * 100
        nota = f"+{dif:.0f}% vs {ciudad_base}" if dif > 0.5 else "Referencia"
        x = barra.get_x() + barra.get_width() / 2
        ax.text(x, precio * 1.02, f"${precio:.2f}\n{nota}", ha="center", va="bottom", fontsize=11, color=TEXTO)
        ax.text(x, -max(d["precio_promedio_plato"]) * 0.11, f"{rest} restaurantes",
                ha="center", va="top", fontsize=9, color=TEXTO_2)
    ax.set_ylim(0, d["precio_promedio_plato"].max() * 1.3)
    ax.yaxis.grid(True, color=GRILLA)
    ax.set_ylabel("USD por plato", color=TEXTO_2)
    _estilo(ax, f"Precio promedio por plato en las {len(d)} ciudades con más restaurantes"
            if len(d) > 1 else "Precio promedio por plato en la ciudad con más restaurantes")
    ax.tick_params(axis="x", labelsize=11, labelcolor=TEXTO, pad=6)
    return _guardar(fig, ruta)


def grafico_p4(df: pd.DataFrame, ruta: Path) -> Path:
    d = df.sort_values("orden_precio").reset_index(drop=True)
    pocos = d["cantidad_restaurantes"] < 30
    colores = [GRIS_MARCA if p else AZUL for p in pocos]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    barras = ax.bar(d["rango_de_precios"], d["score_promedio"], width=0.5, color=colores)
    for barra, s, n, poco in zip(barras, d["score_promedio"], d["cantidad_restaurantes"], pocos):
        x = barra.get_x() + barra.get_width() / 2
        ax.text(x, s + 0.06, f"{s:.2f} ★", ha="center", va="bottom", fontsize=12, color=TEXTO)
        # En dos líneas para que las etiquetas no se encimen cuando hay 4 o 5 grupos
        ax.text(x, -0.35, f"{n} restaurantes" + ("\n(muestra pequeña)" if poco else ""),
                ha="center", va="top", fontsize=9, color=TEXTO_2, linespacing=1.3)
    ax.set_ylim(0, 5.5)
    ax.set_yticks(range(0, 6))
    ax.yaxis.grid(True, color=GRILLA)
    ax.set_ylabel("Calificación promedio (1 a 5)", color=TEXTO_2)
    _estilo(ax, "Calificación promedio según el rango de precios",
            "Escala completa de 1 a 5; en gris, grupos con menos de 30 restaurantes")
    ax.tick_params(axis="x", labelsize=10, labelcolor=TEXTO, pad=6)
    return _guardar(fig, ruta)


GRAFICOS = {"p1": grafico_p1, "p2": grafico_p2, "p3": grafico_p3, "p4": grafico_p4}
