# Cómo ingresar tus propios datos

El pipeline puede procesar tus propios archivos, siempre que tengan la estructura que espera la limpieza. Necesitas **dos tipos de archivo CSV**: uno de restaurantes y uno o más de platos (menús).

### Reglas generales

- Formato **CSV**. Se aceptan separador `,` o `;` y codificación UTF-8 o la de Windows, así que sirve el CSV que guarda Excel en español.
- La **primera fila** debe tener los **encabezados** con los nombres de abajo, en inglés. Mayúsculas y espacios no importan (`Price Range` = `price_range`).
- Mantén las columnas **en el mismo orden** que las plantillas. El pipeline busca las columnas por nombre, así que lo indispensable es que los nombres sean exactos, pero usar el mismo orden evita confusiones.
- Si un texto tiene comas (por ejemplo, la dirección), ponlo entre comillas: `"1038 N Jackson St, Milwaukee, WI, 53202"`. Excel lo hace solo al guardar como CSV.
- Los números pueden usar punto o coma decimal (`4.7` o `4,7`), y los precios pueden llevar `$` o `USD` (`$12.50`, `12,50 USD`, `$1,299.00`).
- Las filas vacías y los restaurantes duplicados (mismo `id`) se eliminan solos.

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

Tienes plantillas listas para copiar en [`plantillas/`](../plantillas/), un ejemplo más grande en [`sample_data/`](../sample_data/) y un set de **datos ficticios con otras ciudades, precios y tipos de local** en [`ejemplos/datos_ficticios/`](../ejemplos/datos_ficticios/) para comprobar que funciona con datos distintos.

### Qué datos acepta y cuáles no

Funciona con **cualquier** ciudad, estado, tipo de local, cantidad de restaurantes y nivel de precios, siempre que se respete el formato. Los resultados, gráficos y el resumen se calculan a partir de tus datos.

Tiene estos límites:
- Las direcciones deben seguir el formato de EE. UU. `calle, ciudad, estado, zip`. Con otro formato (por ejemplo `Av. Larco 123, Miraflores, Lima`) la ciudad se leería mal.
- El rango de precios debe venir como `$` a `$$$$`.
- Los precios se asumen en una sola moneda (el reporte los muestra en USD).
- Solo cuentan los restaurantes con más de 100 calificaciones. Puedes cambiar ese mínimo con la variable `ETL_MIN_RATINGS`.

### 3. Súbelos y ejecuta el pipeline (sin instalar nada)

1. En GitHub, entra a la carpeta [`mis_datos/`](../mis_datos/) de tu copia del repo (tu fork).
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

[← Volver al README](../README.md)
