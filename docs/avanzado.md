# Uso local, automatización y detalles técnicos

## Arquitectura

```mermaid
flowchart LR
    subgraph Fuentes
        A1[CSV en el repo]
        A2["Links: Sheets, Drive, S3"]
        A3[("Bases: Postgres, MySQL, BigQuery")]
    end
    subgraph Pipeline["Pipeline (GitHub Actions)"]
        B[Extract + validación] --> C["Transform: limpieza y reglas de negocio"]
        C --> D[(Warehouse DuckDB)]
        D --> E["BI: 4 preguntas en SQL + gráficos"]
        E --> F{{"Agente Claude: SQL de solo lectura + resumen ejecutivo"}}
    end
    subgraph Salidas
        G[Reporte web en GitHub Pages]
        H[API JSON]
        I[Slack · Discord · Teams]
    end
    A1 & A2 & A3 --> B
    F --> G & H & I
```

**Disparadores:** subir un CSV a `mis_datos/`, el cron de los lunes 8:00 a. m. (Lima) o Run workflow.

## Uso rápido (local)

```bash
git clone https://github.com/christian1995loyaga-sys/agente-bi-delivery
cd agente-bi-delivery
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Opcional: activa el agente con Claude (sin clave se genera un resumen automático)
export ANTHROPIC_API_KEY=tu_clave                    # Windows: set ANTHROPIC_API_KEY=tu_clave

PYTHONPATH=src python -m etl_bi.pipeline --prueba   # datos de prueba, en segundos
PYTHONPATH=src python -m etl_bi.pipeline            # datos completos desde GitHub
```

El reporte queda en `reportes/AAAA-MM-DD/reporte.html`.

Opciones útiles:

| Comando | Para qué |
|:--|:--|
| `--prueba` | Usar los datos de prueba de `sample_data/` |
| `--propios` | Usar tus CSV de `mis_datos/` |
| `--fuente local --carpeta data/raw` | Leer CSV desde una carpeta (`restaurants.csv/` y `restaurant-menus.csv/`) |
| `--fuente url --url-restaurantes … --url-menus …` | Leer desde links (Sheets, Drive, S3, URL) |
| `--fuente db --db-url postgresql+psycopg://...` | Leer desde una base de datos (ver [Conectores](conectores.md)) |
| `--solo-reporte` | Regenerar el reporte sin volver a correr el ETL |
| `--sin-agente` | No usar Claude |

Toda la configuración también se puede pasar por variables de entorno (ver [`.env.example`](../.env.example) y [`src/etl_bi/config.py`](../src/etl_bi/config.py)).

## Reporte publicado en la web (enlace fijo)

Cada ejecución (salvo las de pull requests) publica el reporte en **GitHub Pages**:

- **Último reporte:** `https://<tu-usuario>.github.io/agente-bi-delivery/`
- **Historial:** `…/historial.html`, con todos los reportes anteriores
- **API JSON:** `…/api/latest.json` y `…/api/historial.json`, para que otras apps lean los resultados

Para activarlo, una sola vez (después de la primera ejecución, que crea la rama `gh-pages`):

1. Ve a **Settings → Pages**.
2. En **Build and deployment → Source**, elige **Deploy from a branch**.
3. En **Branch**, elige **gh-pages** y la carpeta **/ (root)**. Presiona **Save**.
4. En 1 o 2 minutos aparece arriba el enlace "Your site is live at …".

## Automatización con GitHub Actions

El workflow [`.github/workflows/pipeline.yml`](../.github/workflows/pipeline.yml):

- corre los tests en cada pull request,
- ejecuta el pipeline **solo** cuando subes o cambias un CSV en `mis_datos/`,
- ejecuta el pipeline **cada lunes a las 8:00 a. m. (hora de Lima)** con los datos completos,
- también se puede lanzar a mano con **Actions → Pipeline ETL + Reporte BI → Run workflow**,
- publica el reporte en GitHub Pages, lo deja como artefacto descargable y muestra el resumen en la página de la ejecución.

Para activar el agente en Actions, agrega tu clave en **Settings → Secrets and variables → Actions → New repository secret** con el nombre `ANTHROPIC_API_KEY`. Nunca pongas la clave en el código.

## El agente

[`src/etl_bi/agent.py`](../src/etl_bi/agent.py) usa la API de Claude (`claude-opus-5-5`) con dos herramientas:

- `ejecutar_sql`: consultas **de solo lectura** sobre el warehouse (se valida la consulta y la conexión se abre en modo `read_only`), para que el agente profundice si lo necesita.
- `entregar_resumen`: devuelve el resumen ejecutivo con un esquema fijo (titular, hallazgos, recomendaciones, limitaciones).

Las consultas que hizo el agente quedan listadas al final del reporte, para que cualquiera pueda verificar de dónde salen las cifras. Si la API falla o no hay clave, el pipeline sigue con un resumen automático.

## Estructura

```
src/etl_bi/
├── config.py     # configuración (fuente, reglas de negocio, rutas, modelo)
├── extract.py    # EXTRACT: GitHub, carpeta local, links o base de datos
├── conectores.py # links (Sheets, Drive, S3…), formatos y mapeo de columnas
├── notificar.py  # avisos a Slack, Discord, Teams o webhook
├── publicar.py   # sitio de GitHub Pages: último reporte, historial y API JSON
├── transform.py  # TRANSFORM: reglas de limpieza (funciones puras y testeadas)
├── load.py       # LOAD: warehouse DuckDB
├── queries.py    # consultas BI (KPIs y 4 preguntas)
├── charts.py     # gráficos PNG
├── agent.py      # agente analista con Claude
├── report.py     # reporte HTML / Markdown
└── pipeline.py   # orquestador y CLI
sample_data/      # datos de prueba pequeños con el mismo formato
plantillas/       # plantillas CSV con los encabezados correctos
mis_datos/        # aquí van tus propios CSV
ejemplos/         # datos ficticios distintos para probar
tests/            # pytest: transformaciones, seguridad del SQL, bucle del agente y prueba de punta a punta
```

## Tests

```bash
pip install pytest && pytest -q
```

## ¿Y la API key de Claude?

Es opcional. Sin ella, el pipeline hace todo igual (ETL, gráficos y reporte), y el resumen ejecutivo lo arma el código con reglas fijas a partir de las cifras. Con la clave, el resumen lo redacta Claude, que además puede hacer sus propias consultas a los datos. El uso de la API tiene costo. Para activarlo, agrega el secreto `ANTHROPIC_API_KEY` en **Settings → Secrets and variables → Actions**.

[← Volver al README](../README.md)
