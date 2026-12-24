"""Prueba el bucle del agente con un cliente falso (sin llamar a la API)."""
from types import SimpleNamespace

import duckdb
import pandas as pd

import anthropic
from etl_bi import agent
from etl_bi.config import Config


class _Bloque(SimpleNamespace):
    pass


class _ClienteFalso:
    def __init__(self, *a, **k):
        self.llamadas = 0
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.llamadas += 1
        if self.llamadas == 1:
            contenido = [_Bloque(type="tool_use", id="t1", name="ejecutar_sql",
                                 input={"sql": "SELECT COUNT(*) AS n FROM master_food_data", "motivo": "contar"})]
            return SimpleNamespace(stop_reason="tool_use", content=contenido, model="falso")
        # El segundo turno debe traer el resultado de la herramienta
        resultado = kwargs["messages"][-1]["content"][0]
        assert resultado["type"] == "tool_result" and "n" in resultado["content"]
        contenido = [_Bloque(type="tool_use", id="t2", name="entregar_resumen", input={
            "titular": "ok", "hallazgos": [], "recomendaciones": [], "limitaciones": []})]
        return SimpleNamespace(stop_reason="tool_use", content=contenido, model="falso")


def test_bucle_del_agente(tmp_path, monkeypatch):
    cfg = Config()
    cfg.warehouse = tmp_path / "w.duckdb"
    with duckdb.connect(str(cfg.warehouse)) as con:
        con.execute("CREATE TABLE master_food_data AS SELECT 1 AS restaurante_id")
    monkeypatch.setattr(anthropic, "Anthropic", _ClienteFalso)
    vacio = pd.DataFrame({"x": [1]})
    resultados = {k: vacio for k in ("p1", "p2", "p3", "p4")}
    r = agent.resumen_con_claude(cfg, resultados, vacio)
    assert r["titular"] == "ok"
    assert r["consultas_del_agente"][0]["motivo"] == "contar"


def test_instrucciones_piden_no_concluir_sin_datos():
    assert "Hipótesis (no verificable con estos datos):" in agent.SYSTEM
    assert "costo de vida" in agent.SYSTEM
