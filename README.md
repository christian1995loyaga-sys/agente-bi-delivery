# Agente BI · Food Delivery

[![Pipeline](https://github.com/christian1995loyaga-sys/agente-bi-delivery/actions/workflows/pipeline.yml/badge.svg)](https://github.com/christian1995loyaga-sys/agente-bi-delivery/actions/workflows/pipeline.yml)
[![Demo en vivo](https://img.shields.io/badge/demo-en%20vivo-257de0)](https://christian1995loyaga-sys.github.io/agente-bi-delivery/)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Claude](https://img.shields.io/badge/agente-Claude-D97757)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)

**Sube datos de restaurantes y obtén un reporte BI para gerencia, sin hacer nada a mano.** Un pipeline en Python limpia los datos, responde 4 preguntas de negocio con SQL, genera gráficos y un resumen ejecutivo (con IA de Claude, opcional) y lo publica en una página web.

### 🌐 [Ver demo en vivo](https://christian1995loyaga-sys.github.io/agente-bi-delivery/)

<a href="https://christian1995loyaga-sys.github.io/agente-bi-delivery/"><img src="docs/captura-reporte.png" alt="Captura del reporte BI" width="720"></a>

## Pruébalo en 2 minutos (sin instalar nada)

1. Haz **Fork** de este repo (arriba a la derecha).
2. En tu copia, entra a **Actions** y activa los workflows si te lo pide.
3. Elige **Pipeline ETL + Reporte BI → Run workflow**, deja **datos = prueba** y presiona el botón verde.
4. Cuando termine (✅), abre la ejecución: verás el resumen ahí mismo y en **Artifacts** podrás descargar `reporte.html`.

No necesitas API key: sin ella, el resumen se genera automáticamente a partir de las cifras.

## Usa tus propios datos

Sube tu `restaurants.csv` y tus `menus*.csv` a la carpeta [`mis_datos/`](mis_datos/) (**Add file → Upload files**). El pipeline corre solo y publica el reporte. Las columnas que necesita están en [docs/datos.md](docs/datos.md) y hay plantillas listas en [`plantillas/`](plantillas/).

También puede leer desde Google Sheets, Drive, S3 o bases como Postgres y BigQuery, y avisar por Slack, Discord o Teams: [docs/conectores.md](docs/conectores.md).

## Qué responde

1. ¿En qué ciudades se concentra la oferta?
2. ¿Cómo se reparten los restaurantes por rango de precio?
3. ¿Qué ciudad es más cara por plato?
4. ¿Pagar más asegura mejor calificación?

## Más información

- [Formato de los datos y errores comunes](docs/datos.md)
- [Conectores e integraciones](docs/conectores.md)
- [Uso local, automatización, arquitectura y el agente](docs/avanzado.md)

**Hecho con:** Python, pandas, DuckDB, SQL, matplotlib, API de Claude (tool use), GitHub Actions y GitHub Pages.

Datos de ejemplo: [Uber Eats USA Restaurants and Menus](https://www.kaggle.com/datasets/ahmedshahriarsakib/uber-eats-usa-restaurants-menus) (Kaggle). Licencia [MIT](LICENSE) · Christian Loyaga
