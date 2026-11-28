"""Testes de regressao dos robos RPA (Sprint 4). Rodam contra o codigo da
Sprint 3 (pasta ../sprint3), usando uma copia temporaria do banco. Rodar:  python -m pytest -q testes
"""
import sys, shutil, sqlite3
from pathlib import Path
import pytest
RAIZ = Path(__file__).resolve().parents[1] / "sprint3"
sys.path.insert(0, str(RAIZ))
import database as db
from rpa import anomaly_response as ar, tag_association as ta, nameplate_pipeline as npl, web_scraper as ws

@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    # copia o banco pra nao sujar o original
    for nome in ("DB_PATH",):
        if hasattr(db, nome):
            origem = Path(getattr(db, nome))
            destino = tmp_path / origem.name
            if origem.exists(): shutil.copy(origem, destino)
            monkeypatch.setattr(db, nome, str(destino))
    db.init_db()
    yield

def _um_ativo():
    return [a for a in db.get_ativos() if a.get("status") == "ativo"][0]

def test_leitura_normal_nao_gera_evento():
    a = _um_ativo()
    leitura = {"tensao_v": a.get("tensao_v") or 380, "corrente_a": (a.get("corrente_nom") or 10) * 0.8,
               "temperatura_c": 60, "vibracao_mm_s": 2.0, "rotacao_rpm": 1750, "potencia_kw": 5, "fator_potencia": 0.88}
    r = ar.avaliar_leitura(a["codigo"], leitura)
    assert r["status"] == "Sucesso" and r["estado_saude"] == "normal" and r["desvios"] == []

def test_vibracao_critica_muda_status_e_registra_evento():
    a = _um_ativo()
    leitura = {"tensao_v": a.get("tensao_v") or 380, "corrente_a": (a.get("corrente_nom") or 10) * 0.8,
               "temperatura_c": 60, "vibracao_mm_s": 9.0, "rotacao_rpm": 1750, "potencia_kw": 5, "fator_potencia": 0.88}
    antes = len(db.get_eventos(codigo=a["codigo"]))
    r = ar.avaliar_leitura(a["codigo"], leitura)
    assert r["estado_saude"] == "critico"
    assert any(d["sensor"] == "vibracao_mm_s" for d in r["desvios"])
    assert len(db.get_eventos(codigo=a["codigo"])) > antes
    assert db.get_ativos(codigo=a["codigo"])[0]["estado_saude"] == "critico"

def test_temperatura_alerta():
    a = _um_ativo()
    leitura = {"tensao_v": a.get("tensao_v") or 380, "corrente_a": (a.get("corrente_nom") or 10) * 0.8,
               "temperatura_c": 90, "vibracao_mm_s": 2.0, "rotacao_rpm": 1750, "potencia_kw": 5, "fator_potencia": 0.88}
    assert ar.avaliar_leitura(a["codigo"], leitura)["estado_saude"] == "alerta"

def test_ativo_inexistente_nao_quebra():
    assert ar.avaliar_leitura("NAO-EXISTE")["status"] == "Erro"

def test_ciclo_completo_roda_para_todos_ativos():
    res = ar.executar_ciclo_monitoramento()
    assert len(res) >= 1 and all(r["status"] == "Sucesso" for r in res)

def test_validacao_de_tag():
    assert ta.validar_tag("") is False

def test_normalizacao_potencia():
    assert npl.normalizar_potencia("7,5 kW") == pytest.approx(7.5)

def test_scraper_usa_cache_quando_existe():
    r = ws.carregar_ultimo_scraping()
    assert r is None or isinstance(r, dict)
