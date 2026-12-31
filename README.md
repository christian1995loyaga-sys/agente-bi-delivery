# Agente BI · Food Delivery

[![Pipeline](https://github.com/christian1995loyaga-sys/agente-bi-delivery/actions/workflows/pipeline.yml/badge.svg)](https://github.com/christian1995loyaga-sys/agente-bi-delivery/actions/workflows/pipeline.yml)
[![Demo en vivo](https://img.shields.io/badge/demo-en%20vivo-257de0)](https://christian1995loyaga-sys.github.io/agente-bi-delivery/)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Agente IA](https://img.shields.io/badge/agente%20IA-Gemini%20%C2%B7%20Claude-8E75B2)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)

**Convierte datos crudos de restaurantes en un reporte BI para gerencia, sin trabajo manual.** Un pipeline limpia los datos, responde 4 preguntas de negocio con SQL y un agente de IA redacta el resumen ejecutivo. El reporte se publica solo en una página web.

### 🌐 [Ver demo en vivo](https://christian1995loyaga-sys.github.io/agente-bi-delivery/) · [Reporte con el dataset completo (836 mil platos)](https://christian1995loyaga-sys.github.io/agente-bi-delivery/reportes/2026-12-16_0732_completos/reporte.html)

<a href="https://christian1995loyaga-sys.github.io/agente-bi-delivery/reportes/2026-12-16_0732_completos/reporte.html"><img src="docs/captura-reporte.png" alt="Captura del reporte BI con resumen del agente de IA" width="720"></a>

## ¿Para qué sirve?

Antes, cada reporte significaba correr notebooks a mano, exportar gráficos y escribir conclusiones. Ahora subes tus CSV (o conectas un link o una base de datos) y en 2 minutos tienes un reporte con KPIs, gráficos y recomendaciones, publicado en un enlace fijo con historial.

Responde: ¿en qué ciudades se concentra la oferta?, ¿cómo se reparte por rango de precio?, ¿qué ciudad es más cara por plato? y ¿pagar más asegura mejor calificación?

## ¿Por qué es un agente?

La IA no rellena una plantilla: recibe los resultados, **decide por su cuenta qué consultas SQL adicionales hacer** sobre los datos (solo lectura) y luego redacta el resumen con cifras verificables. Para comprobar que actuó:

- arriba del reporte aparece un recuadro verde: *"Resumen redactado por Agente IA: Google Gemini (…)"*;
- al final se listan las consultas que el agente eligió ejecutar;
- `api/latest.json` trae el campo `generado_por`.

## Pruébalo en 2 minutos

1. Haz **Fork** de este repo.
2. *(Opcional, gratis y sin tarjeta)* crea una clave en [Google AI Studio](https://aistudio.google.com/apikey) y guárdala en **Settings → Secrets and variables → Actions → New repository secret** con el nombre `GEMINI_API_KEY`. Sin clave funciona igual, con un resumen automático por reglas.
3. En **Actions → Pipeline ETL + Reporte BI → Run workflow**, elige los datos (*prueba*, *completos* o *propios*) y presiona el botón verde.
4. Al terminar, abre la ejecución para ver el resumen y descarga `reporte.html` en **Artifacts**, o mira tu enlace de GitHub Pages ([cómo activarlo](docs/avanzado.md#reporte-publicado-en-la-web-enlace-fijo)).

## Usa tus propios datos

Sube `restaurants.csv` y `menus*.csv` a [`mis_datos/`](mis_datos/) (**Add file → Upload files**) y ejecuta **Run workflow** con *datos = propios* (o enciende el [interruptor](#interruptor-encender-o-apagar) para que se genere solo). Acepta CSV exportados desde Excel (separador `;`, coma decimal, precios con `$` o `USD`). Columnas y errores comunes: [docs/datos.md](docs/datos.md). También lee desde Google Sheets, Drive, S3, Postgres o BigQuery y avisa por Slack o Teams: [docs/conectores.md](docs/conectores.md).

¿Quieres comprobar que aguanta datos desordenados? Usa [`ejemplos/datos_dificiles/`](ejemplos/datos_dificiles/).

## Interruptor: encender o apagar

Las ejecuciones automáticas (cada lunes y al subir datos a `mis_datos/`) están **en pausa por defecto**. Para encenderlas, crea la variable `AGENTE_AUTOMATICO` con valor `on` en **Settings → Secrets and variables → Actions → Variables**; para pausarlas de nuevo, cámbiala a `off` o bórrala. **Run workflow** funciona siempre.

## Más información

[Formato de datos](docs/datos.md) · [Conectores e integraciones](docs/conectores.md) · [Uso local, arquitectura y el agente](docs/avanzado.md)

**Hecho con:** Python, pandas, DuckDB, SQL, matplotlib, agentes de IA con tool use (Gemini, Claude), GitHub Actions y GitHub Pages. 26 tests automáticos.

Datos de ejemplo: [Uber Eats USA Restaurants and Menus](https://www.kaggle.com/datasets/ahmedshahriarsakib/uber-eats-usa-restaurants-menus) (Kaggle). Licencia [MIT](LICENSE) · Christian Loyaga
