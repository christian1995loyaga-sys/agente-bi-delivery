"""Agente con proveedores de IA gratuitos (sin tarjeta), vía API compatible con OpenAI.

Proveedores incluidos:
- Google Gemini (secreto GEMINI_API_KEY, clave gratis en https://aistudio.google.com/apikey)
- Groq (secreto GROQ_API_KEY, clave gratis en https://console.groq.com/keys)
- Cualquier otro compatible con OpenAI (ETL_LLM_BASE_URL + ETL_LLM_API_KEY + ETL_LLM_MODELO),
  por ejemplo OpenRouter, Mistral u Ollama local.

Usa solo la librería estándar (urllib): no agrega dependencias. El agente recibe las
mismas herramientas que con Claude (`ejecutar_sql` de solo lectura y `entregar_resumen`).
"""
from __future__ import annotations

import json
import logging
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

log = logging.getLogger(__name__)


@dataclass
class Proveedor:
    nombre: str
    base_url: str
    api_key: str
    modelo: str
    # Modelos a probar si el configurado ya no existe (los proveedores renombran modelos seguido)
    alternativos: tuple[str, ...] = ()


PRESETS = {
    "gemini": ("Google Gemini", "https://generativelanguage.googleapis.com/v1beta/openai",
               "GEMINI_API_KEY", "gemini-flash-latest", ("gemini-2.5-flash", "gemini-flash-lite-latest")),
    "groq": ("Groq", "https://api.groq.com/openai/v1",
             "GROQ_API_KEY", "openai/gpt-oss-120b", ("llama-3.3-70b-versatile",)),
}


def detectar_proveedor() -> Proveedor | None:
    """Elige el proveedor gratuito según las claves disponibles."""
    modelo_env = os.getenv("ETL_LLM_MODELO", "").strip()
    if os.getenv("ETL_LLM_BASE_URL") and os.getenv("ETL_LLM_API_KEY"):
        return Proveedor("Proveedor compatible con OpenAI", os.environ["ETL_LLM_BASE_URL"].rstrip("/"),
                         os.environ["ETL_LLM_API_KEY"], modelo_env or "gpt-4o-mini")
    for nombre, base, var, modelo, alt in PRESETS.values():
        clave = os.getenv(var, "").strip()
        if clave:
            return Proveedor(nombre, base, clave, modelo_env or modelo, () if modelo_env else alt)
    return None


def herramientas_openai(herramientas: list[dict]) -> list[dict]:
    """Convierte las herramientas del formato de Claude al de OpenAI."""
    return [{"type": "function", "function": {
        "name": h["name"], "description": h["description"], "parameters": h["input_schema"]}}
        for h in herramientas]


class ErrorModelo(RuntimeError):
    """El modelo no existe o fue renombrado."""


class ErrorSaturado(RuntimeError):
    """El modelo está saturado (429/5xx) o no respondió a tiempo tras varios intentos."""


def _post(prov: Proveedor, cuerpo: dict, intentos: int = 2) -> dict:
    req = urllib.request.Request(
        f"{prov.base_url}/chat/completions", data=json.dumps(cuerpo).encode(),
        headers={"Authorization": f"Bearer {prov.api_key}", "Content-Type": "application/json",
                 "User-Agent": "agente-bi-delivery"}, method="POST")
    for intento in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as exc:
            detalle = exc.read().decode(errors="replace")[:300]
            if exc.code in (400, 404) and "model" in detalle.lower():
                raise ErrorModelo(f"modelo {cuerpo['model']!r} no disponible: {detalle}") from exc
            if exc.code in (429, 500, 502, 503, 504):
                if intento == intentos - 1:
                    raise ErrorSaturado(f"{prov.nombre} respondió {exc.code} tras {intentos} intentos") from exc
                espera = (5, 15, 30)[min(intento, 2)]
                log.info("%s respondió %s; reintento en %ss", prov.nombre, exc.code, espera)
                time.sleep(espera)
                continue
            raise RuntimeError(f"{prov.nombre} respondió {exc.code}: {detalle}") from exc
        except (TimeoutError, urllib.error.URLError) as exc:  # red lenta o caída momentánea
            if intento < intentos - 1:
                log.info("%s no respondió a tiempo (%s); reintento", prov.nombre, exc)
                continue
            raise ErrorSaturado(f"{prov.nombre} no respondió tras {intentos} intentos: {exc}") from exc
    raise RuntimeError("sin respuesta")


def chat(prov: Proveedor, mensajes: list[dict], herramientas: list[dict]) -> tuple[dict, str]:
    """Una llamada de chat. Devuelve (mensaje del asistente, modelo usado)."""
    ultimo: Exception | None = None
    for modelo in (prov.modelo, *prov.alternativos):
        try:
            datos = _post(prov, {"model": modelo, "messages": mensajes, "tools": herramientas,
                                 "tool_choice": "auto", "temperature": 0.2})
        except (ErrorModelo, ErrorSaturado) as exc:
            log.info("%s (modelo %s); se prueba otro modelo", exc, modelo)
            ultimo = exc
            continue
        if modelo != prov.modelo:
            # el que funcionó pasa primero; los demás quedan de respaldo para los siguientes pasos
            prov.alternativos = tuple(m for m in (prov.modelo, *prov.alternativos) if m != modelo)
            prov.modelo = modelo
        return datos["choices"][0]["message"], datos.get("model") or modelo
    raise RuntimeError(f"Ningún modelo de {prov.nombre} respondió ({ultimo}); "
                       "puede ser saturación temporal del servicio gratuito")


def correr_agente(prov: Proveedor, system: str, contexto: str, herramientas: list[dict],
                  ejecutar_sql, max_pasos: int) -> dict:
    """Bucle del agente: el modelo decide qué consultas hacer y cuándo entregar el resumen."""
    tools = herramientas_openai(herramientas)
    mensajes = [{"role": "system", "content": system},
                {"role": "user", "content": "Estos son los resultados del pipeline de hoy. "
                                            "Redacta el resumen ejecutivo.\n\n" + contexto}]
    consultas = []
    modelo_usado = prov.modelo
    for paso in range(max_pasos):
        msg, modelo_usado = chat(prov, mensajes, tools)
        llamadas = msg.get("tool_calls") or []
        mensajes.append({"role": "assistant", "content": msg.get("content") or "",
                         **({"tool_calls": llamadas} if llamadas else {})})
        if not llamadas:
            mensajes.append({"role": "user", "content": "Llama a la herramienta `entregar_resumen` "
                                                        "con el resultado final."})
            continue
        for ll in llamadas:
            nombre = ll["function"]["name"]
            try:
                args = json.loads(ll["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = None
            if nombre == "entregar_resumen" and isinstance(args, dict) and "titular" in args:
                resumen = {"titular": str(args["titular"]),
                           "hallazgos": [h for h in args.get("hallazgos", []) if isinstance(h, dict)
                                         and {"pregunta", "titulo", "conclusion"} <= h.keys()],
                           "recomendaciones": [str(x) for x in args.get("recomendaciones", [])],
                           "limitaciones": [str(x) for x in args.get("limitaciones", [])],
                           "consultas_del_agente": consultas,
                           "generado_por": f"Agente IA: {prov.nombre} ({modelo_usado})"}
                log.info("Agente (%s) terminó en %d pasos con %d consultas", modelo_usado, paso + 1,
                         len(consultas))
                return resumen
            if nombre == "ejecutar_sql" and isinstance(args, dict) and "sql" in args:
                log.info("Agente consulta: %s", args.get("motivo", ""))
                salida = ejecutar_sql(args["sql"])
                consultas.append({"motivo": str(args.get("motivo", "")), "sql": args["sql"]})
            else:
                salida = f"ERROR: llamada inválida a {nombre}; revisa los argumentos."
            mensajes.append({"role": "tool", "tool_call_id": ll["id"], "content": salida})
    raise RuntimeError(f"El agente no terminó en {max_pasos} pasos")
