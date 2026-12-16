# Datos "difíciles" de prueba

46 restaurantes y 181 platos de Chicago, Salt Lake City, New Orleans, San Diego y Nashville (cocina peruana, pizza, Korean BBQ, juice bar, café y omakase), guardados como suele hacerlo Excel en español:

| Problema incluido | Cómo lo resuelve el pipeline |
|:--|:--|
| `restaurants.csv` separado por `;` y con codificación de Windows (ñ, é) | Detecta el separador y la codificación |
| `menus.csv` en UTF-8 con BOM, filas vacías y columnas en otro orden | Las columnas se buscan por nombre; las filas vacías se ignoran |
| Encabezados con mayúsculas y espacios (`Name `, `Price_Range`) | Se normalizan a minúsculas sin espacios |
| Coma decimal (`4,6`, `41,85`) y precios como `$35.76`, `USD 8.00`, `16,27`, `$1,299.00` | Se convierten a número |
| Rango de precios con espacios o `N/A`, una columna extra (`Telefono`) | Se limpia; lo desconocido queda como *Sin información* |
| Un restaurante duplicado, uno sin calificación y uno con pocas reseñas por ciudad | Se eliminan |
| Un plato "Gratis" y un plato de un restaurante que no existe | Se descartan |

Resultado esperado: **35 restaurantes en 5 ciudades**, con Chicago a la cabeza.

Para probarlo: sube `restaurants.csv` y `menus.csv` a `mis_datos/` (borra antes los que haya) y ejecuta **Run workflow** con *datos = propios*.
