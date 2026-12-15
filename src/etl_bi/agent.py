"""Agente analista con Claude.

El agente recibe los resultados de las preguntas BI y puede ejecutar consultas
SQL de solo lectura sobre el warehouse para profundizar (por ejemplo, revisar
categorías o ciudades). Al terminar entrega un resumen ejecutivo estructurado
para gerencia mediante la herramienta `entregar_resumen`.

Si no hay credenciales de Anthropic, se genera un resumen automático a partir
de los mismos datos, para que el pipeline nunca se detenga.
"""
from __future__ import annotations

import json
import logging
import os
import re

import pandas as pd

from .config import Config
from .load import consultar

log = logging.getLogger(__name__)

SYSTEM = """Eres un analista de Business Intelligence senior de una startup de delivery \
que evalúa expandirse en Estados Unidos. Trabajas sobre la tabla `master_food_data` \
(DuckDB), con una fila por plato de restaurantes consolidados (más de 100 calificaciones) \
de Uber Eats. Columnas: restaurante_id, nombre_restaurante, score (1-5), ratings, \
category (categorías gastronómicas en minúsculas, separadas por coma), rango_de_precios \
(Económico, Moderadamente caro, Caro, Muy caro, Sin información), calle, ciudad, \
estado_zip, lat, lng, categoria_plato, nombre_plato, price (USD).

Tu tarea: escribir un resumen ejecutivo en español para gerencia.
- Parte de los resultados ya calculados que te paso. Usa `ejecutar_sql` solo si necesitas \
un dato adicional que cambie una recomendación (máximo unas pocas consultas).
- Para métricas por restaurante usa COUNT(DISTINCT restaurante_id): la tabla tiene una fila por plato.
- Cada hallazgo debe citar cifras concretas que salgan de los datos. No inventes números.
- Señala las limitaciones (muestras pequeñas, datos faltantes).
- Lenguaje claro y directo, sin jerga técnica.
Cuando termines, llama a `entregar_resumen` una sola vez con el resultado final."""

HERRAMIENTAS = [
    {
        "name": "ejecutar_sql",
        "description": "Ejecuta una consulta SQL de solo lectura (SELECT o WITH) en DuckDB sobre "
                       "master_food_data y devuelve hasta 50 filas en formato CSV.",
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {"type": "string", "description": "Consulta SELECT/WITH en dialecto DuckDB."},
                "motivo": {"type": "string", "description": "Qué quieres averiguar con esta consulta."},
            },
            "required": ["sql", "motivo"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "name": "entregar_resumen",
        "description": "Entrega el resumen ejecutivo final para gerencia. Llamar una sola vez, al final.",
        "input_schema": {
            "type": "object",
            "properties": {
                "titular": {"type": "string", "description": "Una frase con el mensaje principal."},
                "hallazgos": {
                    "type": "array",
                    "description": "Uno por pregunta (p1 a p4) más hallazgos extra si los hubiera.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "pregunta": {"type": "string", "description": "p1, p2, p3, p4 o 'extra'"},
                            "titulo": {"type": "string"},
                            "conclusion": {"type": "string", "description": "2-3 frases con cifras."},
                        },
                        "required": ["pregunta", "titulo", "conclusion"],
                        "additionalProperties": False,
                    },
                },
                "recomendaciones": {"type": "array", "items": {"type": "string"}},
                "limitaciones": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["titular", "hallazgos", "recomendaciones", "limitaciones"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]

_SOLO_LECTURA = re.compile(r"^\s*(select|with)\b", re.IGNORECASE)
_PROHIBIDO = re.compile(r"\b(insert|update|delete|drop|create|alter|attach|copy|export|install|load|pragma|set)\b",
                        re.IGNORECASE)


def ejecutar_sql_seguro(cfg: Config, sql: str) -> str:
    """Ejecuta SQL de solo lectura (la conexión además se abre en modo read_only)."""
    if not _SOLO_LECTURA.match(sql) or _PROHIBIDO.search(sql):
        return "ERROR: solo se permiten consultas SELECT/WITH de lectura."
    try:
        df = consultar(cfg, sql)
    except Exception as exc:  # el agente recibe el error y puede corregir su consulta
        return f"ERROR: {exc}"
    return df.head(50).to_csv(index=False)


def _contexto(resultados: dict[str, pd.DataFrame], kpis: pd.DataFrame) -> str:
    from .queries import PREGUNTAS

    partes = ["KPIs generales:\n" + kpis.to_csv(index=False)]
    for clave, (titulo, pregunta, _) in PREGUNTAS.items():
        partes.append(f"{clave} - {titulo}: {pregunta}\n{resultados[clave].to_csv(index=False)}")
    return "\n\n".join(partes)


def _hay_credenciales() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"))


def resumen_con_claude(cfg: Config, resultados: dict[str, pd.DataFrame], kpis: pd.DataFrame) -> dict:
    import anthropic

    client = anthropic.Anthropic()
    messages = [{
        "role": "user",
        "content": "Estos son los resultados del pipeline de hoy. Redacta el resumen ejecutivo.\n\n"
                   + _contexto(resultados, kpis),
    }]
    consultas_hechas = []

    for paso in range(cfg.max_pasos_agente):
        response = client.beta.messages.create(
            model=cfg.modelo_claude,
            max_tokens=16000,
            system=SYSTEM,
            tools=HERRAMIENTAS,
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=messages,
        )
        if response.stop_reason == "refusal":
            raise RuntimeError("Claude declinó la solicitud")
        if response.stop_reason == "max_tokens":
            raise RuntimeError("La respuesta del agente se cortó por max_tokens")

        messages.append({"role": "assistant", "content": response.content})
        llamadas = [b for b in response.content if b.type == "tool_use"]

        final = next((b for b in llamadas if b.name == "entregar_resumen"), None)
        if final is not None:
            resumen = dict(final.input)
            resumen["consultas_del_agente"] = consultas_hechas
            resumen["generado_por"] = f"Claude ({response.model})"
            log.info("Agente terminó en %d pasos con %d consultas propias", paso + 1, len(consultas_hechas))
            return resumen

        if response.stop_reason == "pause_turn":
            continue
        if not llamadas:
            messages.append({"role": "user", "content": "Llama a `entregar_resumen` con el resultado final."})
            continue

        resultados_tools = []
        for b in llamadas:
            if b.name == "ejecutar_sql":
                log.info("Agente consulta: %s", b.input.get("motivo", ""))
                salida = ejecutar_sql_seguro(cfg, b.input["sql"])
                consultas_hechas.append({"motivo": b.input.get("motivo", ""), "sql": b.input["sql"]})
                resultados_tools.append({"type": "tool_result", "tool_use_id": b.id, "content": salida,
                                         "is_error": salida.startswith("ERROR")})
            else:
                resultados_tools.append({"type": "tool_result", "tool_use_id": b.id,
                                         "content": f"Herramienta desconocida: {b.name}", "is_error": True})
        messages.append({"role": "user", "content": resultados_tools})

    raise RuntimeError(f"El agente no terminó en {cfg.max_pasos_agente} pasos")


def resumen_automatico(resultados: dict[str, pd.DataFrame], kpis: pd.DataFrame) -> dict:
    """Resumen determinista (sin IA) a partir de los mismos resultados."""
    p1, p2, p3, p4 = (resultados[k] for k in ("p1", "p2", "p3", "p4"))
    k = kpis.iloc[0]
    top, seg = p1.iloc[0], p1.iloc[1]
    pct = p2.set_index("rango_de_precios")["porcentaje"]
    caro, barato = p3.iloc[0], p3.iloc[-1]
    dif = (caro["precio_promedio_plato"] / barato["precio_promedio_plato"] - 1) * 100
    p4i = p4.set_index("rango_de_precios")
    chicos = p4[p4["cantidad_restaurantes"] < 30]["rango_de_precios"].tolist()

    return {
        "titular": f"{top['ciudad']} y {seg['ciudad']} lideran la oferta consolidada y el mercado es "
                   f"mayoritariamente económico ({pct.get('Económico', 0):.0f}% de los restaurantes).",
        "hallazgos": [
            {"pregunta": "p1", "titulo": "Penetración geográfica",
             "conclusion": f"{top['ciudad']} ({top['cantidad_restaurantes']}) y {seg['ciudad']} "
                           f"({seg['cantidad_restaurantes']}) concentran la mayor cantidad de restaurantes "
                           f"consolidados de {int(k['ciudades'])} ciudades analizadas."},
            {"pregunta": "p2", "titulo": "Oportunidad de precio",
             "conclusion": f"El {pct.get('Económico', 0):.1f}% de los restaurantes es Económico y el "
                           f"{pct.get('Moderadamente caro', 0):.1f}% Moderadamente caro; el segmento Caro "
                           f"representa {pct.get('Caro', 0):.1f}%."},
            {"pregunta": "p3", "titulo": "Precio por ciudad",
             "conclusion": f"{caro['ciudad']} es la ciudad más cara (${caro['precio_promedio_plato']:.2f} por plato), "
                           f"{dif:.0f}% más que {barato['ciudad']} (${barato['precio_promedio_plato']:.2f})."},
            {"pregunta": "p4", "titulo": "Precio vs. calidad",
             "conclusion": "La calificación promedio es similar entre rangos: "
                           + ", ".join(f"{r} {v:.2f}" for r, v in p4i["score_promedio"].items())
                           + ". Pagar más no garantiza mejor experiencia."},
        ],
        "recomendaciones": [
            f"Priorizar el lanzamiento en {top['ciudad']} y {seg['ciudad']}.",
            "Enfocar la propuesta de valor en el segmento económico y moderado.",
            f"Usar {caro['ciudad']} para pedidos de mayor ticket y {barato['ciudad']} para volumen.",
        ],
        "limitaciones": [
            f"Grupos con muestra pequeña: {', '.join(chicos)}." if chicos else "Sin grupos con muestra pequeña.",
            f"{pct.get('Sin información', 0):.1f}% de restaurantes sin rango de precios en la fuente.",
        ],
        "consultas_del_agente": [],
        "generado_por": "Resumen automático (sin IA)",
    }


def generar_resumen(cfg: Config, resultados: dict[str, pd.DataFrame], kpis: pd.DataFrame) -> dict:
    if cfg.usar_agente and _hay_credenciales():
        try:
            return resumen_con_claude(cfg, resultados, kpis)
        except Exception as exc:
            log.warning("El agente falló (%s); se usa el resumen automático", exc)
    else:
        log.info("Sin ANTHROPIC_API_KEY: se usa el resumen automático")
    return resumen_automatico(resultados, kpis)


def a_json(resumen: dict) -> str:
    return json.dumps(resumen, ensure_ascii=False, indent=2)
