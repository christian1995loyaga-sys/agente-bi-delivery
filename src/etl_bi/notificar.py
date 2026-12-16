"""Notificaciones: avisa por Slack, Discord, Microsoft Teams o cualquier webhook cuando hay un reporte nuevo.

Configura ETL_WEBHOOK_URL (como secreto). El formato se detecta por la URL:
- Slack:    https://hooks.slack.com/services/...
- Discord:  https://discord.com/api/webhooks/...
- Teams:    https://<org>.webhook.office.com/... o un flujo de Power Automate
- Otro:     se envía el JSON completo del reporte (útil para Zapier, Make, n8n, tu propia API)

Uso:
    python -m etl_bi.notificar --reporte salida/2026-12-16 --url-reporte https://.../
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import urllib.request
from pathlib import Path

log = logging.getLogger(__name__)


def _texto(datos: dict, url_reporte: str | None) -> str:
    k, ej, r = datos["kpis"], datos["ejecucion"], datos["resumen"]
    lineas = [
        f"📊 Nuevo reporte BI ({ej.get('datos')})",
        r["titular"],
        f"{int(k['restaurantes']):,} restaurantes · {int(k['ciudades'])} ciudades · "
        f"${k['precio_promedio_plato']:.2f} por plato · {k['score_promedio']:.2f} ★",
    ]
    lineas += [f"• {x}" for x in r["recomendaciones"][:3]]
    if url_reporte:
        lineas.append(f"Ver reporte: {url_reporte}")
    return "\n".join(lineas)


def construir_payload(webhook: str, datos: dict, url_reporte: str | None) -> dict:
    texto = _texto(datos, url_reporte)
    if "hooks.slack.com" in webhook:
        return {"text": texto}
    if "discord.com/api/webhooks" in webhook or "discordapp.com/api/webhooks" in webhook:
        return {"content": texto[:1990]}
    if "webhook.office.com" in webhook or "logic.azure.com" in webhook or "powerautomate" in webhook:
        return {"type": "message", "attachments": [{
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": {"type": "AdaptiveCard", "version": "1.4",
                        "body": [{"type": "TextBlock", "text": t, "wrap": True} for t in texto.split("\n")]}}]}
    return {"texto": texto, "url_reporte": url_reporte, "reporte": datos}


def enviar(webhook: str, payload: dict) -> int:
    req = urllib.request.Request(webhook, data=json.dumps(payload, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)-7s %(message)s")
    p = argparse.ArgumentParser(description="Envía una notificación con el resumen del reporte")
    p.add_argument("--reporte", required=True, type=Path, help="Carpeta del reporte (con datos.json)")
    p.add_argument("--url-reporte", default=os.getenv("ETL_URL_REPORTE"))
    a = p.parse_args(argv)

    webhook = os.getenv("ETL_WEBHOOK_URL", "").strip()
    if not webhook:
        log.info("Sin ETL_WEBHOOK_URL: no se envía notificación")
        return
    datos = json.loads((a.reporte / "datos.json").read_text(encoding="utf-8"))
    try:
        estado = enviar(webhook, construir_payload(webhook, datos, a.url_reporte))
        log.info("Notificación enviada (HTTP %s)", estado)
    except Exception as exc:  # una notificación fallida no debe romper el pipeline
        log.warning("No se pudo enviar la notificación: %s", exc)


if __name__ == "__main__":
    main()
