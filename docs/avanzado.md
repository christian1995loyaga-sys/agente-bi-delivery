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
        E --> F{{"Agente IA (Gemini o Claude): SQL de solo lectura + resumen ejecutivo"}}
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

# Opcional: activa el agente de IA (sin clave se genera un resumen automático)
export GEMINI_API_KEY=tu_clave                       # gratis: https://aistudio.google.com/apikey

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
| `--sin-agente` | No usar IA (resumen automático) |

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

**Interruptor:** la variable de repositorio `AGENTE_AUTOMATICO` con valor `off` (o `apagado`) pausa las ejecuciones automáticas (lunes y al subir datos); quedan registradas como omitidas. `on` o borrar la variable las reactiva. Run workflow y las pruebas de los PR no se ven afectados.

Para activar el agente en Actions, agrega tu clave en **Settings → Secrets and variables → Actions → New repository secret** con el nombre `GEMINI_API_KEY` (gratis) o `ANTHROPIC_API_KEY`. Nunca pongas la clave en el código.

## El agente

[`src/etl_bi/agent.py`](../src/etl_bi/agent.py) es un agente con uso de herramientas (tool use). Recibe los resultados de las 4 preguntas y puede llamar a:

- `ejecutar_sql`: consultas **de solo lectura** sobre el warehouse (se valida la consulta y la conexión se abre en modo `read_only`). El modelo decide si necesita más datos y qué preguntar.
- `entregar_resumen`: devuelve el resumen ejecutivo con un esquema fijo (titular, hallazgos, recomendaciones, limitaciones).

El reporte indica arriba qué modelo lo redactó y lista al final las consultas que hizo el agente, para que cualquiera pueda verificar de dónde salen las cifras. El mismo dato está en `api/latest.json` (campo `generado_por`).

**Proveedores**, en este orden según los secretos que existan:

| Secreto | Proveedor | Costo |
|:--|:--|:--|
| `ANTHROPIC_API_KEY` | Claude (`claude-opus-5-5`) | De pago |
| `GEMINI_API_KEY` | Google Gemini ([crear clave](https://aistudio.google.com/apikey)) | Gratis, sin tarjeta, con límites diarios |
| `GROQ_API_KEY` | Groq ([crear clave](https://console.groq.com/keys)) | Gratis, sin tarjeta, con límites |
| `ETL_LLM_BASE_URL` + `ETL_LLM_API_KEY` | Cualquier API compatible con OpenAI (OpenRouter, Mistral, Ollama…) | Según el proveedor |

Para elegir otro modelo del proveedor, define la variable `ETL_LLM_MODELO`. Si el modelo por defecto deja de existir, el agente prueba uno alternativo. Si la IA falla o se acaba el límite gratuito, el pipeline sigue con el resumen automático y el reporte lo avisa.

Nota: en el nivel gratuito de Gemini, Google puede usar lo que se envía para mejorar sus productos. No uses datos confidenciales con la clave gratuita.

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
├── agent.py      # agente analista (Claude) y resumen automático
├── llm_gratis.py # agente con Gemini, Groq u otra API compatible con OpenAI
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

## ¿Necesito pagar una API key?

No. Sin clave, el pipeline hace todo igual (ETL, gráficos y reporte) y el resumen lo arma el código con reglas fijas. Con la clave gratuita de Gemini (`GEMINI_API_KEY`), el resumen lo redacta un agente de IA que además consulta los datos por su cuenta.

[← Volver al README](../README.md)
