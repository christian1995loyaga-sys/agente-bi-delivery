# Datos de prueba

Muestra pequeña (42 restaurantes y unos 600 platos) tomada del dataset real, con el **mismo formato** que los archivos completos, para probar el pipeline en segundos y sin internet.

Incluye a propósito casos "sucios" para ver la limpieza en acción:

- restaurantes sin calificación (se eliminan en el filtro de calidad),
- restaurantes con 100 calificaciones o menos (no son "consolidados"),
- restaurantes sin rango de precios (aparecen como *Sin información*),
- platos con precio negativo, cero o no numérico (se descartan),
- menús partidos en 2 archivos, como los originales.

Las cifras de los reportes hechos con estos datos **no** representan el mercado real; sirven solo para probar.

Para usar tus propios datos, reemplaza estos CSV por otros con las mismas columnas y corre:

```bash
PYTHONPATH=src python -m etl_bi.pipeline --fuente local --carpeta sample_data
```
