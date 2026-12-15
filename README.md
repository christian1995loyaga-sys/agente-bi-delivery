# Agente BI · Food Delivery

Pipeline ETL **automatizado** + **agente con Claude** que lee los datos, ejecuta las transformaciones y genera un **reporte BI para gerencia** (KPIs, gráficos y resumen ejecutivo) con un solo comando o de forma programada en GitHub Actions.

Es la versión automatizada de mi trabajo manual en notebooks de Databricks ([loyaga-proyecto-etl-delivery](https://github.com/christian1995loyaga-sys/loyaga-proyecto-etl-delivery)), que solo se usa como fuente de datos de lectura.

![Ejemplo de gráfico](reportes/ejemplo/p3.png)

## ¿Qué hace?

```
 Fuente (GitHub / CSV local / base SQL)
        │  EXTRACT   lectura y consolidación de archivos o tablas
        ▼
 TRANSFORM  limpieza de precios, rangos de precio, dirección → ciudad,
        │   filtro de calidad, restaurantes consolidados (>100 calificaciones), JOIN
        ▼
 LOAD       tabla master_food_data en un warehouse DuckDB (+ historial de ejecuciones)
        ▼
 BI         4 preguntas de negocio en SQL → CSV + gráficos PNG
        ▼
 AGENTE     Claude analiza los resultados, puede hacer sus propias consultas SQL
        │   (solo lectura) y redacta el resumen ejecutivo
        ▼
 REPORTE    reporte.html autocontenido + resumen.md + resumen.json
```

| Pregunta | Resultado del reporte de ejemplo |
|:--|:--|
| 1. Penetración geográfica | Milwaukee (123) y Seattle (119) concentran la mayor oferta consolidada. |
| 2. Oportunidad de precio | 67 % de los restaurantes es Económico; el segmento Caro no llega al 1 %. |
| 3. Precio por ciudad | Seattle es 26 % más cara por plato que Milwaukee. |
| 4. Precio vs. calidad | Pagar más no garantiza mejor calificación (≈4.6 ★ en todos los rangos). |

Mira el reporte completo en [`reportes/ejemplo/`](reportes/ejemplo/) (descarga `reporte.html` y ábrelo en el navegador).

## Pruébalo sin instalar nada (desde GitHub)

No necesitas instalar Python ni tener una API key. GitHub ejecuta todo en sus servidores, gratis para repos públicos.

1. Haz **fork** del repo (botón *Fork* arriba a la derecha) para tener tu propia copia. Si eres el dueño, sáltate este paso.
2. Entra a la pestaña **Actions**. En un fork, la primera vez presiona *I understand my workflows, go ahead and enable them*.
3. En la lista de la izquierda elige **Pipeline ETL + Reporte BI**.
4. Presiona **Run workflow**, deja **datos = prueba** y vuelve a presionar **Run workflow** (el botón verde).
5. Aparece una ejecución llamada **"Reporte BI · datos PRUEBA"**. Espera 1 o 2 minutos al check verde ✅ y entra a ella.
6. Verás el resumen en la misma página. La primera línea dice qué datos se usaron y cuántas filas se leyeron (con los datos de prueba: 42 restaurantes y 609 platos).
7. Abajo, en **Artifacts**, descarga `reporte-bi-datos-prueba-…`, descomprime el zip y abre **`reporte.html`** con tu navegador. Arriba del reporte, un recuadro amarillo indica que son datos de prueba.

> Las ejecuciones llamadas **"PR: …"** son las pruebas automáticas de cada pull request. No las uses para ver tu reporte; usa **Run workflow**.

Para correrlo con los datos completos (63 mil restaurantes), elige **datos = completos** en el paso 4.

### ¿Y la API key de Claude?

Es opcional. Sin ella, el pipeline hace todo igual (ETL, gráficos y reporte), y el resumen ejecutivo lo arma el código con reglas fijas a partir de las cifras. Con la clave, el resumen lo redacta Claude, que además puede hacer sus propias consultas a los datos. El uso de la API tiene costo. Para activarlo, agrega el secreto `ANTHROPIC_API_KEY` en **Settings → Secrets and variables → Actions**.

### Datos de prueba

[`sample_data/`](sample_data/) tiene una muestra pequeña con el mismo formato que los datos reales, con casos "sucios" incluidos para ver la limpieza en acción. Puedes reemplazarla por tus propios CSV con las mismas columnas.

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
| `--fuente local --carpeta data/raw` | Leer CSV desde una carpeta (`restaurants.csv/` y `restaurant-menus.csv/`) |
| `--fuente db --db-url postgresql+psycopg://...` | Leer las tablas `restaurants` y `restaurant_menus` desde una base SQL (instala `sqlalchemy` y el driver) |
| `--solo-reporte` | Regenerar el reporte sin volver a correr el ETL |
| `--sin-agente` | No usar Claude |

Toda la configuración también se puede pasar por variables de entorno (ver [`.env.example`](.env.example) y [`src/etl_bi/config.py`](src/etl_bi/config.py)).

## Automatización con GitHub Actions

El workflow [`.github/workflows/pipeline.yml`](.github/workflows/pipeline.yml):

- corre los tests en cada pull request,
- ejecuta el pipeline **cada lunes a las 8:00 a. m. (hora de Lima)** o cuando presionas **Actions → Pipeline ETL + Reporte BI → Run workflow**,
- deja el reporte como artefacto descargable y muestra el resumen en la página de la ejecución.

Para activar el agente en Actions, agrega tu clave en **Settings → Secrets and variables → Actions → New repository secret** con el nombre `ANTHROPIC_API_KEY`. Nunca pongas la clave en el código.

## El agente

[`src/etl_bi/agent.py`](src/etl_bi/agent.py) usa la API de Claude (`claude-opus-5-5`) con dos herramientas:

- `ejecutar_sql`: consultas **de solo lectura** sobre el warehouse (se valida la consulta y la conexión se abre en modo `read_only`), para que el agente profundice si lo necesita.
- `entregar_resumen`: devuelve el resumen ejecutivo con un esquema fijo (titular, hallazgos, recomendaciones, limitaciones).

Las consultas que hizo el agente quedan listadas al final del reporte, para que cualquiera pueda verificar de dónde salen las cifras. Si la API falla o no hay clave, el pipeline sigue con un resumen automático.

## Estructura

```
src/etl_bi/
├── config.py     # configuración (fuente, reglas de negocio, rutas, modelo)
├── extract.py    # EXTRACT: GitHub, carpeta local o base de datos SQL
├── transform.py  # TRANSFORM: reglas de limpieza (funciones puras y testeadas)
├── load.py       # LOAD: warehouse DuckDB
├── queries.py    # consultas BI (KPIs y 4 preguntas)
├── charts.py     # gráficos PNG
├── agent.py      # agente analista con Claude
├── report.py     # reporte HTML / Markdown
└── pipeline.py   # orquestador y CLI
sample_data/      # datos de prueba pequeños con el mismo formato
tests/            # pytest: transformaciones, seguridad del SQL, bucle del agente y prueba de punta a punta
```

## Tests

```bash
pip install pytest && pytest -q
```

## Fuente de datos

Dataset público *Uber Eats USA Restaurants and Menus* (Kaggle): 63,469 restaurantes y una muestra de 836,350 platos.
https://www.kaggle.com/datasets/ahmedshahriarsakib/uber-eats-usa-restaurants-menus

## Licencia

[MIT](LICENSE) · Christian Loyaga
