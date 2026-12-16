"""Prueba de punta a punta con los datos de sample_data/ (sin internet ni API key)."""
import json
from pathlib import Path

from etl_bi import pipeline

RAIZ = Path(__file__).resolve().parents[1]


def test_pipeline_completo_con_datos_de_prueba(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    pipeline.main(["--fuente", "local", "--carpeta", str(RAIZ / "sample_data"), "--sin-agente"])

    carpeta = next((tmp_path / "reportes").iterdir())
    for archivo in ["reporte.html", "resumen.json", "resumen.md", "p1.png", "p2.png", "p3.png", "p4.png"]:
        assert (carpeta / archivo).exists(), archivo
    resumen = json.loads((carpeta / "resumen.json").read_text(encoding="utf-8"))
    assert len(resumen["hallazgos"]) == 4
    # El reporte debe decir claramente qué datos se usaron
    assert "Datos usados: PRUEBA" in (carpeta / "reporte.html").read_text(encoding="utf-8")
    assert "leídos 42 restaurantes" in (carpeta / "resumen.md").read_text(encoding="utf-8")


def test_pipeline_con_datos_ficticios_distintos(tmp_path, monkeypatch):
    """Otras ciudades, estados, precios y tipos de local: el pipeline debe adaptarse."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    pipeline.main(["--fuente", "local", "--carpeta", str(RAIZ / "ejemplos" / "datos_ficticios"), "--sin-agente"])

    carpeta = next((tmp_path / "reportes").iterdir())
    resumen = json.loads((carpeta / "resumen.json").read_text(encoding="utf-8"))
    assert resumen["titular"].startswith("Denver y Miami")
    assert "Muy caro" in resumen["titular"]
    assert "Miami es la ciudad más cara" in resumen["hallazgos"][2]["conclusion"]


def test_pipeline_con_datos_dificiles(tmp_path, monkeypatch):
    """CSV como los exporta Excel en español: ';', cp1252, coma decimal, '$', BOM, duplicados."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    pipeline.main(["--fuente", "local", "--carpeta", str(RAIZ / "ejemplos" / "datos_dificiles"), "--sin-agente"])

    datos = json.loads(next((tmp_path / "reportes").iterdir()).joinpath("datos.json").read_text(encoding="utf-8"))
    assert datos["ejecucion"]["restaurantes_master"] == 35
    assert datos["kpis"]["ciudades"] == 5
    assert datos["preguntas"]["p1"]["filas"][0]["ciudad"] == "Chicago"
