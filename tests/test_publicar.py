import json
from pathlib import Path

from etl_bi import pipeline
from etl_bi.publicar import publicar

RAIZ = Path(__file__).resolve().parents[1]


def test_publicar_sitio_con_historial(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    pipeline.main(["--fuente", "local", "--carpeta", str(RAIZ / "sample_data"), "--sin-agente"])
    reporte = next((tmp_path / "reportes").iterdir())
    sitio = tmp_path / "site"
    sitio.mkdir()

    publicar(reporte, sitio, "r1", "https://example.com")
    publicar(reporte, sitio, "r2", "https://example.com")

    assert "Historial de reportes" in (sitio / "index.html").read_text(encoding="utf-8")
    historial = json.loads((sitio / "api" / "historial.json").read_text(encoding="utf-8"))
    assert {h["id"] for h in historial} == {"r1", "r2"}
    latest = json.loads((sitio / "api" / "latest.json").read_text(encoding="utf-8"))
    assert latest["ejecucion"]["datos"] == "PRUEBA"
    assert set(latest["preguntas"]) == {"p1", "p2", "p3", "p4"}
    assert (sitio / "reportes" / "r1" / "p1.png").exists()
