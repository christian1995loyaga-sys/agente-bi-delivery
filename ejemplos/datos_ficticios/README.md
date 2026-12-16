# Datos ficticios para probar con información distinta

Datos **inventados** para comprobar que el pipeline funciona con cualquier conjunto que respete el formato, no solo con el dataset original de Uber Eats.

Qué cambia respecto al dataset original:

| | Dataset original | Estos datos |
|:--|:--|:--|
| Ciudades | Milwaukee, Seattle, Lynnwood… | Denver (CO), Miami (FL), Boston (MA), Austin (TX), Phoenix (AZ) |
| Tipos de local | Comida rápida, pizza, india… | Steakhouse, Vegan, Seafood, Ramen, Food Truck, Bakery, BBQ, Fine Dining |
| Precios | Mayoría económico | Mayoría muy caro ($$$$), platos de $3 a más de $100 |
| Formato de precio | `12.99 USD` | Mezcla de `12.99 USD` y `12.99` |

También trae errores a propósito para ver la limpieza: restaurantes sin calificación, con menos de 100 calificaciones, sin rango de precios, una dirección con "Suite" y platos con precio 0, negativo o texto.

**Resultado esperado** (46 restaurantes y 223 platos leídos): quedan 37 restaurantes consolidados, Denver (12) y Miami (9) lideran, el segmento más grande es *Muy caro* y Miami es la ciudad más cara por plato.

## Cómo probarlo

1. Descarga `restaurants.csv`, `menus_1.csv` y `menus_2.csv` de esta carpeta.
2. Súbelos a la carpeta [`mis_datos/`](../../mis_datos/) (Add file → Upload files → Commit changes).
3. Ve a **Actions → Pipeline ETL + Reporte BI → Run workflow**, elige **datos = propios** y presiona el botón verde.
4. Descarga el artefacto `reporte-bi-datos-propios-…` y abre `reporte.html`.

Cuando termines, borra esos archivos de `mis_datos/` para volver a usar tus datos.
