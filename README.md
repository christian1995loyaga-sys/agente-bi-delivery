# Agente BI · Food Delivery

[![Pipeline](https://github.com/christian1995loyaga-sys/agente-bi-delivery/actions/workflows/pipeline.yml/badge.svg)](https://github.com/christian1995loyaga-sys/agente-bi-delivery/actions/workflows/pipeline.yml)
[![Demo en vivo](https://img.shields.io/badge/demo-en%20vivo-257de0)](https://christian1995loyaga-sys.github.io/agente-bi-delivery/)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Agente IA](https://img.shields.io/badge/agente%20IA-Gemini%20%C2%B7%20Claude-8E75B2)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)

**Sube datos de restaurantes y obtén un reporte BI para gerencia, sin hacer nada a mano.** Un pipeline en Python limpia los datos, responde 4 preguntas de negocio con SQL, genera gráficos y un resumen ejecutivo redactado por un agente de IA que consulta los datos por su cuenta y lo publica en una página web.

### 🌐 [Ver demo en vivo](https://christian1995loyaga-sys.github.io/agente-bi-delivery/)

<a href="https://christian1995loyaga-sys.github.io/agente-bi-delivery/"><img src="docs/captura-reporte.png" alt="Captura del reporte BI" width="720"></a>

## Pruébalo en 2 minutos (sin instalar nada)

1. Haz **Fork** de este repo (arriba a la derecha).
2. En tu copia, entra a **Actions** y activa los workflows si te lo pide.
3. Elige **Pipeline ETL + Reporte BI → Run workflow**, deja **datos = prueba** y presiona el botón verde.
4. Cuando termine (✅), abre la ejecución: verás el resumen ahí mismo y en **Artifacts** podrás descargar `reporte.html`.

## Activa el agente de IA (gratis, sin tarjeta)

1. Entra a [Google AI Studio](https://aistudio.google.com/apikey) con tu cuenta de Google y presiona **Create API key**. Es gratis y no pide tarjeta.
2. En tu repo: **Settings → Secrets and variables → Actions → New repository secret**, nombre `GEMINI_API_KEY`, pega la clave y guarda.
3. Vuelve a correr **Run workflow**. Arriba del reporte verás *"Resumen redactado por Agente IA: Google Gemini (…)"* y, al final, las consultas SQL que el agente decidió hacer.

Sin clave todo funciona igual, con un resumen automático basado en reglas. También acepta Groq, Claude u otra API compatible: ver [docs/avanzado.md](docs/avanzado.md#el-agente).

## Usa tus propios datos

Sube tu `restaurants.csv` y tus `menus*.csv` a la carpeta [`mis_datos/`](mis_datos/) (**Add file → Upload files**). El pipeline corre solo y publica el reporte. Las columnas que necesita están en [docs/datos.md](docs/datos.md) y hay plantillas listas en [`plantillas/`](plantillas/).

También puede leer desde Google Sheets, Drive, S3 o bases como Postgres y BigQuery, y avisar por Slack, Discord o Teams: [docs/conectores.md](docs/conectores.md).

## Encender o apagar las ejecuciones automáticas

Por defecto el agente corre solo cada lunes y cada vez que subes datos a `mis_datos/`. Para pausarlo sin tocar código:

1. Ve a **Settings → Secrets and variables → Actions → pestaña Variables → New repository variable**.
2. Nombre `AGENTE_AUTOMATICO`, valor `off`. Guarda.

Para volver a encenderlo, cambia el valor a `on` o borra la variable. **Run workflow** siempre funciona, aunque esté apagado.

## Qué responde

1. ¿En qué ciudades se concentra la oferta?
2. ¿Cómo se reparten los restaurantes por rango de precio?
3. ¿Qué ciudad es más cara por plato?
4. ¿Pagar más asegura mejor calificación?

## Más información

- [Formato de los datos y errores comunes](docs/datos.md)
- [Conectores e integraciones](docs/conectores.md)
- [Uso local, automatización, arquitectura y el agente](docs/avanzado.md)

**Hecho con:** Python, pandas, DuckDB, SQL, matplotlib, agentes de IA con tool use (Gemini, Claude), GitHub Actions y GitHub Pages.

Datos de ejemplo: [Uber Eats USA Restaurants and Menus](https://www.kaggle.com/datasets/ahmedshahriarsakib/uber-eats-usa-restaurants-menus) (Kaggle). Licencia [MIT](LICENSE) · Christian Loyaga
