# Conectores e integraciones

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

[← Volver al README](../README.md)
