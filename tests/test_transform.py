import pandas as pd

from etl_bi.agent import ejecutar_sql_seguro, resumen_automatico
from etl_bi.config import Config
from etl_bi.transform import construir_master, limpiar_precio_menu, mapear_precios, separar_direccion

MAPA = Config().mapa_precios


def _restaurantes():
    return pd.DataFrame({
        "id": [1, 2, 3],
        "position": [1, 2, 3],
        "name": ["A", "B", "C"],
        "score": [4.5, None, 4.0],
        "ratings": [200, 300, 50],
        "category": ["Pizza ", "Burgers", "Sushi"],
        "price_range": ["$", "$$", None],
        "full_address": ["Suite 5, 1 Main St, Seattle, WA, 98101",
                         "2 Elm St, Milwaukee, WI, 53202",
                         "3 Oak St, Seattle, WA, 98102"],
        "zip_code": ["98101", "53202", "98102"],
        "lat": [0.0, 0.0, 0.0],
        "lng": [0.0, 0.0, 0.0],
    })


def _menus():
    return pd.DataFrame({
        "restaurant_id": [1, 1, 2, 3],
        "category": ["x"] * 4,
        "name": ["p1", "p2", "p3", "p4"],
        "description": ["d"] * 4,
        "price": ["10.50 USD", "-1 USD", "8,25 USD", "abc"],
    })


def test_mapear_precios_etiqueta_nulos():
    df = mapear_precios(_restaurantes().rename(columns={"price_range": "rango_de_precios"}), MAPA)
    assert df["rango_de_precios"].tolist() == ["Económico", "Moderadamente caro", "Sin información"]


def test_separar_direccion_lee_desde_el_final():
    df = separar_direccion(_restaurantes().rename(columns={"full_address": "direccion_completa"}))
    assert df.loc[0, "ciudad"] == "Seattle"
    assert df.loc[0, "calle"] == "Suite 5, 1 Main St"
    assert df.loc[1, "estado_zip"] == "WI, 53202"


def test_limpiar_precio_descarta_invalidos():
    df = limpiar_precio_menu(_menus().rename(columns={"description": "descripcion"}))
    assert df["price"].tolist() == [10.5, 8.25]
    assert "descripcion" not in df.columns


def test_master_solo_restaurantes_consolidados_con_score():
    master = construir_master(_restaurantes(), _menus(), MAPA, min_ratings=100)
    # B no tiene score y C tiene < 100 ratings: solo queda A con su plato válido
    assert master["restaurante_id"].unique().tolist() == [1]
    assert master["price"].tolist() == [10.5]
    assert master.loc[0, "category"] == "pizza"


def test_sql_del_agente_es_solo_lectura(tmp_path):
    cfg = Config()
    cfg.warehouse = tmp_path / "no_existe.duckdb"
    assert ejecutar_sql_seguro(cfg, "DROP TABLE master_food_data").startswith("ERROR")
    assert ejecutar_sql_seguro(cfg, "SELECT 1; DELETE FROM x").startswith("ERROR")


def test_resumen_automatico_tiene_las_4_preguntas():
    res = {
        "p1": pd.DataFrame({"ciudad": ["Milwaukee", "Seattle"], "cantidad_restaurantes": [123, 119]}),
        "p2": pd.DataFrame({"rango_de_precios": ["Económico", "Caro"], "cantidad_restaurantes": [9, 1],
                            "porcentaje": [90.0, 10.0]}),
        "p3": pd.DataFrame({"ciudad": ["Seattle", "Milwaukee"], "precio_promedio_plato": [12.0, 9.5],
                            "cantidad_platos": [1, 1], "cantidad_restaurantes": [1, 1]}),
        "p4": pd.DataFrame({"rango_de_precios": ["Económico", "Caro"], "score_promedio": [4.6, 4.4],
                            "cantidad_restaurantes": [100, 4], "orden_precio": [1, 3]}),
    }
    kpis = pd.DataFrame([{"ciudades": 2}])
    r = resumen_automatico(res, kpis)
    assert [h["pregunta"] for h in r["hallazgos"]] == ["p1", "p2", "p3", "p4"]
    assert "Milwaukee" in r["titular"]


def test_validar_columnas_mensaje_claro():
    import pytest
    from etl_bi.extract import COLUMNAS_MENUS, validar_columnas

    df = pd.DataFrame({"restaurant_id": [1], "name": ["x"]})
    with pytest.raises(ValueError, match="le faltan columnas: category, price"):
        validar_columnas(df, COLUMNAS_MENUS, "menús")


def test_carpeta_propia_con_archivos_sueltos(tmp_path):
    import shutil
    from pathlib import Path

    from etl_bi.extract import extraer

    plantillas = Path(__file__).resolve().parents[1] / "plantillas"
    shutil.copy(plantillas / "restaurants.csv", tmp_path / "restaurants.csv")
    shutil.copy(plantillas / "menus.csv", tmp_path / "menus_1.csv")
    cfg = Config()
    cfg.fuente, cfg.carpeta_local = "local", tmp_path
    restaurantes, menus = extraer(cfg)
    assert len(restaurantes) == 2 and len(menus) == 3
    master = construir_master(restaurantes, menus, MAPA, min_ratings=100)
    assert set(master["ciudad"]) == {"Milwaukee"}


def test_a_numero_formatos_de_precio():
    import pandas as pd
    from etl_bi.transform import a_numero
    s = pd.Series(["$12.50", "12,50", "USD 8", "8.00 USD", "$1,299.00", "1.299,00", "Gratis", None])
    assert a_numero(s).tolist()[:6] == [12.5, 12.5, 8.0, 8.0, 1299.0, 1299.0]
    assert a_numero(s).isna().tolist()[6:] == [True, True]
