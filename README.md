# Agente BI · Food Delivery

[![Pipeline](https://github.com/christian1995loyaga-sys/agente-bi-delivery/actions/workflows/pipeline.yml/badge.svg)](https://github.com/christian1995loyaga-sys/agente-bi-delivery/actions/workflows/pipeline.yml)
[![Demo en vivo](https://img.shields.io/badge/demo-en%20vivo-257de0)](https://christian1995loyaga-sys.github.io/agente-bi-delivery/)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/warehouse-DuckDB-FFF000?logo=duckdb&logoColor=black)
![Claude](https://img.shields.io/badge/agente-Claude-D97757)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)

**De datos crudos a un reporte para gerencia, sin intervención manual.** Pipeline ETL automatizado con un agente de IA (Claude) que lee datos de cualquier origen (CSV, links, bases en la nube), los limpia, responde preguntas de negocio con SQL y publica un reporte BI con KPIs, gráficos y resumen ejecutivo en un enlace web que se actualiza solo.

> *An automated ETL + AI analyst pipeline that turns raw restaurant data into an executive BI report, published to a live URL on every run.*

### 🌐 [Ver demo en vivo](https://christian1995loyaga-sys.github.io/agente-bi-delivery/) · [Historial de reportes](https://christian1995loyaga-sys.github.io/agente-bi-delivery/historial.html) · [API JSON](https://christian1995loyaga-sys.github.io/agente-bi-delivery/api/latest.json)

<a href="https://christian1995loyaga-sys.github.io/agente-bi-delivery/"><img src="docs/captura-reporte.png" alt="Captura del reporte BI" width="720"></a>

## El problema y la solución

En la versión original ([notebooks de Databricks](https://github.com/christian1995loyaga-sys/loyaga-proyecto-etl-delivery)), cada reporte requería correr notebooks a mano, exportar gráficos y redactar conclusiones. Este proyecto automatiza todo el ciclo:

| Antes (manual) | Ahora (automatizado) |
|:--|:--|
| Correr notebooks uno por uno | El pipeline corre solo: al subir datos, cada lunes o con un botón |
| Datos fijos en archivos del curso | Datos desde CSV, Google Sheets, Drive, S3, Postgres, BigQuery… |
| Conclusiones escritas a mano | Un agente de IA analiza, consulta los datos y redacta el resumen |
| Gráficos exportados y enviados por correo | Reporte web con enlace fijo, historial y API JSON |
| Sin validación de entrada | Validación de columnas, mensajes claros y 20+ tests automáticos |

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

## Qué responde

| Pregunta de negocio | Resultado con el dataset de ejemplo (63 mil restaurantes de Uber Eats) |
|:--|:--|
| 1. ¿Dónde está la oferta consolidada? | Milwaukee (123) y Seattle (119) concentran la mayor oferta. |
| 2. ¿Cómo se distribuye por precio? | 67 % de los restaurantes es Económico; el segmento Caro no llega al 1 %. |
| 3. ¿Qué ciudad es más cara? | Seattle es 26 % más cara por plato que Milwaukee. |
| 4. ¿Pagar más asegura mejor calidad? | No: la calificación es similar (≈4.6 ★) entre rangos. |

## Tecnologías y habilidades demostradas

- **Ingeniería de datos:** ETL modular en Python (pandas), warehouse analítico con DuckDB, validación de esquemas, historial de cargas.
- **Analítica y BI:** SQL analítico (CTE, funciones de ventana), KPIs y visualización con criterios de diseño (matplotlib).
- **IA aplicada:** agente con la API de Claude y uso de herramientas (tool use): consulta el warehouse con SQL de solo lectura y entrega un resumen estructurado. Tiene una alternativa determinista si no hay API key.
- **Automatización y DevOps:** GitHub Actions (CI, cron, disparadores por cambios, despliegue a GitHub Pages), configuración por variables y secretos.
- **Integración:** conectores a links y bases en la nube (SQLAlchemy), API JSON, webhooks a Slack, Discord y Teams.
- **Calidad:** más de 20 tests con pytest, incluidas pruebas de punta a punta con datos de prueba y datos ficticios distintos.

## Contenido

- [Pruébalo sin instalar nada](#pruébalo-sin-instalar-nada-desde-github)
- [Cómo ingresar tus propios datos](#cómo-ingresar-tus-propios-datos)
- [Conectores: links y bases de datos](#conectores-conecta-tus-propios-datos)
- [Integraciones](#integraciones)
- [Uso local](#uso-rápido-local)
- [Reporte publicado en la web](#reporte-publicado-en-la-web-enlace-fijo)
- [El agente](#el-agente)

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

Para correrlo con los datos completos (63 mil restaurantes), elige **datos = completos** en el paso 4. Para usar tus propios archivos, mira [Cómo ingresar tus propios datos](#cómo-ingresar-tus-propios-datos).

### ¿Y la API key de Claude?

Es opcional. Sin ella, el pipeline hace todo igual (ETL, gráficos y reporte), y el resumen ejecutivo lo arma el código con reglas fijas a partir de las cifras. Con la clave, el resumen lo redacta Claude, que además puede hacer sus propias consultas a los datos. El uso de la API tiene costo. Para activarlo, agrega el secreto `ANTHROPIC_API_KEY` en **Settings → Secrets and variables → Actions**.

### Datos de prueba

[`sample_data/`](sample_data/) tiene una muestra pequeña con el mismo formato que los datos reales, con casos "sucios" incluidos para ver la limpieza en acción. Puedes reemplazarla por tus propios CSV con las mismas columnas.

## Cómo ingresar tus propios datos

El pipeline puede procesar tus propios archivos, siempre que tengan la estructura que espera la limpieza. Necesitas **dos tipos de archivo CSV**: uno de restaurantes y uno o más de platos (menús).

### Reglas generales

- Formato **CSV** separado por **comas**, con codificación **UTF-8** (en Excel: *Guardar como → CSV UTF-8*).
- La **primera fila** debe tener los **encabezados** con los nombres exactos de abajo, en minúsculas y en inglés.
- Mantén las columnas **en el mismo orden** que las plantillas. El pipeline busca las columnas por nombre, así que lo indispensable es que los nombres sean exactos, pero usar el mismo orden evita confusiones.
- Si un texto tiene comas (por ejemplo, la dirección), ponlo entre comillas: `"1038 N Jackson St, Milwaukee, WI, 53202"`. Excel lo hace solo al guardar como CSV.
- Usa **punto** como separador decimal (`4.7`, `-87.90`).

### 1. Archivo de restaurantes: `restaurants.csv`

Una fila por restaurante, en este orden:

| # | Columna | Obligatoria | Tipo | Ejemplo | Para qué se usa |
|:-:|:--|:-:|:--|:--|:--|
| 1 | `id` | Sí | número entero, único | `2279` | Une el restaurante con sus platos |
| 2 | `position` | No | número | `21` | No se usa (se mantiene por compatibilidad) |
| 3 | `name` | Sí | texto | `Bollywood Grill` | Nombre del restaurante |
| 4 | `score` | Sí | número de 1 a 5 | `4.7` | Calificación. Vacío o 0 = se descarta el restaurante |
| 5 | `ratings` | Sí | número | `159` | Cantidad de calificaciones. Solo cuentan los que tienen **más de 100** |
| 6 | `category` | Sí | texto | `"Indian, Vegetarian"` | Categorías gastronómicas |
| 7 | `price_range` | Sí | `$`, `$$`, `$$$`, `$$$$` o vacío | `$` | Rango de precio. Vacío u otro valor = *Sin información* |
| 8 | `full_address` | Sí | texto `calle, ciudad, estado, zip` | `"1038 N Jackson St, Milwaukee, WI, 53202"` | Se extrae la **ciudad** (debe ir en ese formato, separada por comas) |
| 9 | `zip_code` | No | texto | `53202` | No se usa en los cálculos |
| 10 | `lat` | Sí | número decimal | `43.0448625` | Latitud |
| 11 | `lng` | Sí | número decimal | `-87.9041301` | Longitud |

### 2. Archivo(s) de platos: `menus.csv`

Una fila por plato. Puede ser un solo archivo o varios (`menus_1.csv`, `menus_2.csv`, …) con las mismas columnas:

| # | Columna | Obligatoria | Tipo | Ejemplo | Para qué se usa |
|:-:|:--|:-:|:--|:--|:--|
| 1 | `restaurant_id` | Sí | número entero | `2279` | Debe coincidir con un `id` de `restaurants.csv` |
| 2 | `category` | Sí | texto | `Picked for you` | Sección del menú |
| 3 | `name` | Sí | texto | `Butter Chicken` | Nombre del plato |
| 4 | `description` | No | texto | `Boneless tandoori chicken…` | Se descarta para ahorrar memoria |
| 5 | `price` | Sí | número, con o sin `USD` | `14.95 USD` o `14.95` | Precio. Vacío, 0, negativo o no numérico = se descarta el plato |

### Ejemplo mínimo

`restaurants.csv`
```csv
id,position,name,score,ratings,category,price_range,full_address,zip_code,lat,lng
2279,21,Bollywood Grill,4.7,159,"Indian, Vegetarian",$,"1038 N Jackson St, Milwaukee, WI, 53202",53202,43.0448625,-87.9041301
```

`menus.csv`
```csv
restaurant_id,category,name,description,price
2279,Picked for you,Butter Chicken,Boneless tandoori chicken,14.95 USD
2279,Picked for you,Basmati Rice,,5.00 USD
```

Tienes plantillas listas para copiar en [`plantillas/`](plantillas/), un ejemplo más grande en [`sample_data/`](sample_data/) y un set de **datos ficticios con otras ciudades, precios y tipos de local** en [`ejemplos/datos_ficticios/`](ejemplos/datos_ficticios/) para comprobar que funciona con datos distintos.

### Qué datos acepta y cuáles no

Funciona con **cualquier** ciudad, estado, tipo de local, cantidad de restaurantes y nivel de precios, siempre que se respete el formato. Los resultados, gráficos y el resumen se calculan a partir de tus datos.

Tiene estos límites:
- Las direcciones deben seguir el formato de EE. UU. `calle, ciudad, estado, zip`. Con otro formato (por ejemplo `Av. Larco 123, Miraflores, Lima`) la ciudad se leería mal.
- El rango de precios debe venir como `$` a `$$$$`.
- Los precios se asumen en una sola moneda (el reporte los muestra en USD).
- Solo cuentan los restaurantes con más de 100 calificaciones. Puedes cambiar ese mínimo con la variable `ETL_MIN_RATINGS`.

### 3. Súbelos y ejecuta el pipeline (sin instalar nada)

1. En GitHub, entra a la carpeta [`mis_datos/`](mis_datos/) de tu copia del repo (tu fork).
2. Presiona **Add file → Upload files**, arrastra tu `restaurants.csv` y tus `menus*.csv`, y presiona **Commit changes**.
3. Ve a **Actions → Pipeline ETL + Reporte BI → Run workflow**, elige **datos = propios** y presiona el botón verde.
4. Abre la ejecución **"Reporte BI · datos PROPIOS"**. El recuadro del reporte te dice cuántas filas se leyeron y cuántas quedaron tras la limpieza.

En tu computadora, pon los archivos en `mis_datos/` y corre `PYTHONPATH=src python -m etl_bi.pipeline --propios`.

### Si algo falla

El pipeline revisa los archivos antes de limpiarlos y te dice qué corregir. Por ejemplo:

```
Al archivo de menús le faltan columnas: price.
  Columnas encontradas: restaurant_id, category, name, precio
  Columnas obligatorias: restaurant_id, category, name, price
```

| Mensaje | Qué revisar |
|:--|:--|
| `le faltan columnas` | Que los encabezados tengan los nombres exactos de las tablas de arriba |
| `En 'mis_datos' falta restaurants.csv` | Que los archivos estén dentro de `mis_datos/` y sus nombres empiecen con `restaurants` y `menus` |
| `no quedó ningún dato` | Que haya restaurantes con `score`, con más de 100 `ratings` y platos con precio válido cuyo `restaurant_id` coincida con un `id` |
| `direcciones no tienen el formato` (aviso) | Que `full_address` sea `calle, ciudad, estado, zip` |

## Conectores: conecta tus propios datos

Además de CSV en el repo, el pipeline lee desde **links** y **bases de datos en la nube**. Se configura con variables, sin tocar código.

### Desde links (Google Sheets, Drive, Dropbox, OneDrive, S3, cualquier URL)

Formatos aceptados: CSV, Excel (`.xlsx`), Parquet y JSON. Los links "para compartir" se convierten solos en descarga directa.

| Origen | Ejemplo de link |
|:--|:--|
| Google Sheets (compartido con "cualquiera con el enlace") | `https://docs.google.com/spreadsheets/d/<id>/edit#gid=0` |
| Google Drive | `https://drive.google.com/file/d/<id>/view` |
| Dropbox / OneDrive | `https://www.dropbox.com/s/…/restaurants.csv?dl=0` |
| Amazon S3 / Google Cloud Storage | `s3://mi-bucket/restaurants.parquet` · `gs://mi-bucket/menus.csv` |
| Cualquier URL pública | `https://mi-servidor.com/export/menus.csv` |

En GitHub: **Settings → Secrets and variables → Actions → Variables → New repository variable**:

| Variable | Valor |
|:--|:--|
| `ETL_FUENTE` | `url` |
| `ETL_URL_RESTAURANTES` | link a la tabla de restaurantes |
| `ETL_URL_MENUS` | link(s) a los menús, separados por coma si son varios |

Luego **Run workflow → datos = conector**. Con `ETL_FUENTE` definida, la ejecución de los lunes también usa tu conector.

En local: `PYTHONPATH=src python -m etl_bi.pipeline --fuente url --url-restaurantes "<link>" --url-menus "<link1>,<link2>"`

### Desde bases de datos (Postgres, MySQL, SQL Server, BigQuery, Snowflake, SQLite)

Cualquier base compatible con SQLAlchemy. Guarda la cadena de conexión como **secreto** `ETL_DB_URL`, porque incluye la contraseña, y la variable `ETL_FUENTE=db`:

| Base | `ETL_DB_URL` |
|:--|:--|
| PostgreSQL (Supabase, Neon, AWS RDS, Cloud SQL) | `postgresql+psycopg://usuario:clave@host:5432/base` |
| MySQL / MariaDB | `mysql+pymysql://usuario:clave@host:3306/base` |
| Google BigQuery | `bigquery://mi-proyecto/mi_dataset` |
| SQLite | `sqlite:///ruta/archivo.db` |

Por defecto lee las tablas `restaurants` y `restaurant_menus`. Si tus tablas o columnas se llaman distinto, usa `ETL_TABLA_RESTAURANTES` y `ETL_TABLA_MENUS`, o escribe tu propia consulta con alias en `ETL_SQL_RESTAURANTES` y `ETL_SQL_MENUS`:

```sql
SELECT local_id AS id, nombre AS name, puntaje AS score, resenas AS ratings, rubro AS category,
       nivel_precio AS price_range, direccion AS full_address, lat, lng
FROM locales
```

Instala los drivers con `pip install -r requirements-conectores.txt`. En Actions se instalan solos con datos = conector.

### Columnas con otros nombres

Si tus archivos usan otros nombres de columna, no hace falta editarlos. Define `ETL_MAPEO_COLUMNAS` con un JSON:

```json
{"restaurantes": {"nombre": "name", "puntaje": "score", "direccion": "full_address"},
 "menus": {"local_id": "restaurant_id", "precio": "price"}}
```

## Integraciones

- **Notificaciones:** guarda un webhook de Slack, Discord o Microsoft Teams como secreto `ETL_WEBHOOK_URL` y recibirás el titular, los KPIs y el link al reporte cada vez que se genere uno. Con cualquier otra URL (Zapier, Make, n8n o tu propia API) se envía el JSON completo del reporte.
- **API JSON:** `…/api/latest.json` en GitHub Pages trae KPIs, resultados de las 4 preguntas y el resumen. Sirve para Power BI, Looker Studio, Excel (Datos → Desde la web) o tu propia app.
- **CLI y librería Python:** `python -m etl_bi.pipeline --help`, o importa los módulos (`etl_bi.extract`, `etl_bi.transform`…) en tu propio código.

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
| `--fuente db --db-url postgresql+psycopg://...` | Leer desde una base de datos (ver [Conectores](#conectores-conecta-tus-propios-datos)) |
| `--solo-reporte` | Regenerar el reporte sin volver a correr el ETL |
| `--sin-agente` | No usar Claude |

Toda la configuración también se puede pasar por variables de entorno (ver [`.env.example`](.env.example) y [`src/etl_bi/config.py`](src/etl_bi/config.py)).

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

El workflow [`.github/workflows/pipeline.yml`](.github/workflows/pipeline.yml):

- corre los tests en cada pull request,
- ejecuta el pipeline **solo** cuando subes o cambias un CSV en `mis_datos/`,
- ejecuta el pipeline **cada lunes a las 8:00 a. m. (hora de Lima)** con los datos completos,
- también se puede lanzar a mano con **Actions → Pipeline ETL + Reporte BI → Run workflow**,
- publica el reporte en GitHub Pages, lo deja como artefacto descargable y muestra el resumen en la página de la ejecución.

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

## Fuente de datos

Dataset público *Uber Eats USA Restaurants and Menus* (Kaggle): 63,469 restaurantes y una muestra de 836,350 platos.
https://www.kaggle.com/datasets/ahmedshahriarsakib/uber-eats-usa-restaurants-menus

## Licencia

[MIT](LICENSE) · Christian Loyaga
