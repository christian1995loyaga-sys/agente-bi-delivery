"""Consultas BI sobre la tabla maestra (una fila por plato).

Las métricas por restaurante usan COUNT(DISTINCT restaurante_id) para no
sobrerrepresentar a los restaurantes con menús extensos.
"""
from __future__ import annotations

T = "master_food_data"

KPIS = f"""
SELECT COUNT(DISTINCT restaurante_id)          AS restaurantes,
       COUNT(*)                                AS platos,
       COUNT(DISTINCT ciudad)                  AS ciudades,
       ROUND(AVG(price), 2)                    AS precio_promedio_plato,
       ROUND(MEDIAN(price), 2)                 AS precio_mediano_plato,
       (SELECT ROUND(AVG(score), 2) FROM (SELECT DISTINCT restaurante_id, score FROM {T}))
                                               AS score_promedio
FROM {T}
"""

P1_TOP_CIUDADES = f"""
SELECT ciudad, COUNT(DISTINCT restaurante_id) AS cantidad_restaurantes
FROM {T}
WHERE ciudad IS NOT NULL
GROUP BY ciudad
ORDER BY cantidad_restaurantes DESC
LIMIT 5
"""

P2_RANGO_PRECIOS = f"""
SELECT rango_de_precios,
       COUNT(DISTINCT restaurante_id) AS cantidad_restaurantes,
       ROUND(100.0 * COUNT(DISTINCT restaurante_id)
             / SUM(COUNT(DISTINCT restaurante_id)) OVER (), 2) AS porcentaje
FROM {T}
GROUP BY rango_de_precios
ORDER BY cantidad_restaurantes DESC
"""

P3_PRECIO_TOP3 = f"""
WITH top3 AS (
    SELECT ciudad FROM {T}
    WHERE ciudad IS NOT NULL
    GROUP BY ciudad
    ORDER BY COUNT(DISTINCT restaurante_id) DESC
    LIMIT 3
)
SELECT m.ciudad,
       ROUND(AVG(m.price), 2)           AS precio_promedio_plato,
       COUNT(*)                         AS cantidad_platos,
       COUNT(DISTINCT m.restaurante_id) AS cantidad_restaurantes
FROM {T} m JOIN top3 t ON m.ciudad = t.ciudad
GROUP BY m.ciudad
ORDER BY precio_promedio_plato DESC
"""

P4_PRECIO_CALIDAD = f"""
WITH restaurantes AS (
    SELECT DISTINCT restaurante_id, rango_de_precios, score
    FROM {T}
    WHERE rango_de_precios <> 'Sin información'
)
SELECT rango_de_precios,
       ROUND(AVG(score), 3) AS score_promedio,
       COUNT(*)             AS cantidad_restaurantes,
       CASE rango_de_precios
            WHEN 'Económico' THEN 1 WHEN 'Moderadamente caro' THEN 2
            WHEN 'Caro' THEN 3 WHEN 'Muy caro' THEN 4 END AS orden_precio
FROM restaurantes
GROUP BY rango_de_precios
ORDER BY orden_precio
"""

PREGUNTAS = {
    "p1": ("Penetración geográfica", "¿Cuáles son las 5 ciudades con más restaurantes consolidados?", P1_TOP_CIUDADES),
    "p2": ("Oportunidad de precio", "¿Cómo se distribuyen los restaurantes según su rango de precios?", P2_RANGO_PRECIOS),
    "p3": ("Precio por ciudad", "En las 3 ciudades con más restaurantes, ¿cuál es el precio promedio por plato?", P3_PRECIO_TOP3),
    "p4": ("Precio vs. calidad", "¿Un restaurante más caro garantiza una mejor calificación?", P4_PRECIO_CALIDAD),
}
