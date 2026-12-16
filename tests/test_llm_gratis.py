"""Prueba el agente con proveedor gratuito (Gemini/Groq) usando respuestas falsas."""
import json

import duckdb
import pandas as pd

from etl_bi import agent, llm_gratis
from etl_bi.config import Config


def _cfg(tmp_path):
    cfg = Config()
    cfg.warehouse = tmp_path / "w.duckdb"
    with duckdb.connect(str(cfg.warehouse)) as con:
        con.execute("CREATE TABLE master_food_data AS SELECT 1 AS restaurante_id")
    return cfg


def _llamada(id_, nombre, args):
    return {"id": id_, "type": "function", "function": {"name": nombre, "arguments": json.dumps(args)}}


def test_detecta_gemini_y_prioridad(monkeypatch):
    for v in ("GEMINI_API_KEY", "GROQ_API_KEY", "ETL_LLM_BASE_URL", "ETL_LLM_API_KEY", "ETL_LLM_MODELO"):
        monkeypatch.delenv(v, raising=False)
    assert llm_gratis.detectar_proveedor() is None
    monkeypatch.setenv("GROQ_API_KEY", "g")
    assert llm_gratis.detectar_proveedor().nombre == "Groq"
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    prov = llm_gratis.detectar_proveedor()
    assert prov.nombre == "Google Gemini" and "generativelanguage" in prov.base_url


def test_bucle_agente_gratis(tmp_path, monkeypatch):
    cfg = _cfg(tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    cuerpos = []

    def falso_post(prov, cuerpo, intentos=3):
        cuerpos.append(cuerpo)
        if cuerpo["model"] == "gemini-flash-latest":  # simula un modelo renombrado
            raise llm_gratis.ErrorModelo("no existe")
        if len(cuerpos) == 2:
            msg = {"role": "assistant", "content": None, "tool_calls": [
                _llamada("c1", "ejecutar_sql", {"sql": "SELECT COUNT(*) AS n FROM master_food_data",
                                                "motivo": "contar"})]}
        else:
            ultimo = cuerpo["messages"][-1]
            assert ultimo["role"] == "tool" and ultimo["content"].startswith("n")
            msg = {"role": "assistant", "content": None, "tool_calls": [
                _llamada("c2", "entregar_resumen", {"titular": "ok", "hallazgos": [
                    {"pregunta": "p1", "titulo": "t", "conclusion": "c"}],
                    "recomendaciones": ["r"], "limitaciones": []})]}
        return {"model": cuerpo["model"], "choices": [{"message": msg}]}

    monkeypatch.setattr(llm_gratis, "_post", falso_post)
    vacio = pd.DataFrame({"x": [1]})
    r = agent.generar_resumen(cfg, {k: vacio for k in ("p1", "p2", "p3", "p4")}, vacio)
    assert r["titular"] == "ok"
    assert r["generado_por"] == "Agente IA: Google Gemini (gemini-2.5-flash)"
    assert r["consultas_del_agente"][0]["motivo"] == "contar"
    assert cuerpos[1]["tools"][0]["function"]["name"] == "ejecutar_sql"


def test_si_la_ia_falla_usa_resumen_automatico(tmp_path, monkeypatch):
    cfg = _cfg(tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    def falla(*a, **k):
        raise RuntimeError("caído")

    monkeypatch.setattr(llm_gratis, "_post", falla)
    monkeypatch.setattr(agent, "resumen_automatico", lambda r, k: {"generado_por": "Resumen automático (sin IA)"})
    r = agent.generar_resumen(cfg, {}, pd.DataFrame())
    assert r["generado_por"].endswith("la IA no respondió en esta ejecución")


def test_reintenta_si_hay_timeout(monkeypatch):
    llamadas = []

    class _Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"choices": []}'

    def falso_urlopen(req, timeout):
        llamadas.append(1)
        if len(llamadas) == 1:
            raise TimeoutError("The read operation timed out")
        return _Resp()

    monkeypatch.setattr(llm_gratis.urllib.request, "urlopen", falso_urlopen)
    prov = llm_gratis.Proveedor("X", "https://x", "k", "m")
    assert llm_gratis._post(prov, {"model": "m"}) == {"choices": []}
    assert len(llamadas) == 2


def test_si_un_modelo_esta_saturado_prueba_otro(monkeypatch):
    usados = []

    def falso_post(prov, cuerpo, intentos=2):
        usados.append(cuerpo["model"])
        if cuerpo["model"] == "a":
            raise llm_gratis.ErrorSaturado("503")
        return {"model": cuerpo["model"], "choices": [{"message": {"content": "hola"}}]}

    monkeypatch.setattr(llm_gratis, "_post", falso_post)
    prov = llm_gratis.Proveedor("X", "https://x", "k", "a", ("b",))
    msg, modelo = llm_gratis.chat(prov, [], [])
    assert modelo == "b" and usados == ["a", "b"]
    assert prov.modelo == "b" and prov.alternativos == ("a",)
