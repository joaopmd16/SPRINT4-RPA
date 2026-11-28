"""
RPA Module: Anomaly Response Engine — Sprint 3 (Pilar 2)

Motor de regras que recebe leituras de sensores (baseline vindo do
SimuladorSensorIoT, no lugar do modelo de ML/DL que alimentaria este mesmo
fluxo em producao), compara com limiares tecnicos, dispara alertas,
grava o evento no log historico e atualiza o estado de saude do ativo
(normal / alerta / critico) sem intervencao manual — encerrando o ciclo
completo do Digital Twin: sensor -> deteccao -> registro -> status.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import logging
from datetime import datetime

import database as db
from utils.mock_data import SimuladorSensorIoT

log = logging.getLogger("rpa.anomaly_response")

# Limiares tecnicos curados a partir de normas de referencia do setor:
#   - Vibracao: ISO 10816-3 (severidade por faixa de maquinas de porte medio/industrial)
#   - Temperatura: NEMA MG-1 (elevacao de temperatura, classe de isolamento F, com margem de servico)
#   - Corrente/Tensao: percentual sobre os valores nominais de placa de cada ativo
LIMIARES_TEMPERATURA_C = {"alerta": 85.0, "critico": 100.0}
LIMIARES_VIBRACAO_MM_S = {"alerta": 4.5, "critico": 7.1}
LIMIAR_CORRENTE_PCT    = {"alerta": 1.10, "critico": 1.30}   # x corrente_nom
LIMIAR_TENSAO_DESVIO   = {"alerta": 0.05, "critico": 0.10}   # desvio abs. % sobre tensao_v nominal

ACOES_SUGERIDAS = {
    "temperatura_c": {
        "alerta":  "Verificar ventilacao e carga do motor; inspecionar filtros de ar.",
        "critico": "Parar o equipamento e inspecionar rolamentos/enrolamento antes de religar.",
    },
    "vibracao_mm_s": {
        "alerta":  "Agendar analise de vibracao (balanceamento/alinhamento) na proxima janela de manutencao.",
        "critico": "Interromper a operacao: risco de falha mecanica (rolamento ou desalinhamento severo).",
    },
    "corrente_a": {
        "alerta":  "Checar a carga mecanica acoplada e as condicoes da rede eletrica.",
        "critico": "Desligar o motor: sobrecarga sustentada pode danificar o enrolamento.",
    },
    "tensao_v": {
        "alerta":  "Monitorar a rede eletrica; verificar quedas/picos na alimentacao.",
        "critico": "Acionar a equipe eletrica: tensao fora da faixa segura de operacao.",
    },
}

ESTADOS_SAUDE = ["normal", "alerta", "critico"]


def _severidade(valor: float, limiares: dict) -> str | None:
    if valor >= limiares["critico"]:
        return "critico"
    if valor >= limiares["alerta"]:
        return "alerta"
    return None


def _detectar_desvios(leitura: dict, ativo: dict) -> list:
    """Compara a leitura contra os limiares e retorna a lista de desvios encontrados."""
    desvios = []

    t = leitura.get("temperatura_c")
    if t is not None:
        sev = _severidade(t, LIMIARES_TEMPERATURA_C)
        if sev:
            desvios.append(("temperatura_c", t, LIMIARES_TEMPERATURA_C[sev], sev))

    v = leitura.get("vibracao_mm_s")
    if v is not None:
        sev = _severidade(v, LIMIARES_VIBRACAO_MM_S)
        if sev:
            desvios.append(("vibracao_mm_s", v, LIMIARES_VIBRACAO_MM_S[sev], sev))

    corrente = leitura.get("corrente_a")
    nominal_i = ativo.get("corrente_nom")
    if corrente is not None and nominal_i:
        pct = corrente / float(nominal_i)
        sev = _severidade(pct, LIMIAR_CORRENTE_PCT)
        if sev:
            desvios.append(("corrente_a", corrente, round(nominal_i * LIMIAR_CORRENTE_PCT[sev], 2), sev))

    tensao = leitura.get("tensao_v")
    nominal_v = ativo.get("tensao_v")
    if tensao is not None and nominal_v:
        desvio_pct = abs(tensao - nominal_v) / float(nominal_v)
        sev = _severidade(desvio_pct, LIMIAR_TENSAO_DESVIO)
        if sev:
            limite_v = round(nominal_v * (1 + LIMIAR_TENSAO_DESVIO[sev]), 1)
            desvios.append(("tensao_v", tensao, limite_v, sev))

    return desvios


def avaliar_leitura(codigo: str, leitura: dict = None) -> dict:
    """
    RPA: avalia uma leitura de sensor contra os limiares tecnicos, registra
    eventos para cada desvio encontrado e atualiza o estado de saude do
    ativo. Se `leitura` nao for informada, coleta uma nova via sensor
    simulado e persiste-a (mesma logica de coleta da Sprint 2).
    """
    inicio = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    ativos = db.get_ativos(codigo=codigo)
    if not ativos:
        return {"codigo": codigo, "status": "Erro", "mensagem": f"Ativo '{codigo}' nao encontrado."}
    ativo = ativos[0]

    try:
        if leitura is None:
            sim = SimuladorSensorIoT(ativo["id"], codigo, ativo)
            leitura = sim.coletar()
            db.insert_leitura(ativo["id"], leitura)
    except Exception as exc:
        log.error("Falha ao coletar leitura para %s: %s", codigo, exc)
        db.registrar_execucao("rpa_resposta_anomalia", "erro", 0, 1,
                              {"codigo": codigo, "erro": str(exc)}, inicio)
        return {"codigo": codigo, "status": "Erro", "mensagem": f"Falha na coleta: {exc}"}

    try:
        desvios = _detectar_desvios(leitura, ativo)
    except Exception as exc:
        log.error("Falha ao avaliar limiares para %s: %s", codigo, exc)
        db.registrar_execucao("rpa_resposta_anomalia", "erro", 0, 1,
                              {"codigo": codigo, "erro": str(exc)}, inicio)
        return {"codigo": codigo, "status": "Erro", "mensagem": f"Falha na avaliacao: {exc}"}

    status_anterior = ativo.get("estado_saude") or "normal"
    if not desvios:
        novo_status = "normal"
    elif any(d[3] == "critico" for d in desvios):
        novo_status = "critico"
    else:
        novo_status = "alerta"

    eventos_gerados = []
    for sensor, valor, limite, sev in desvios:
        mensagem = f"{sensor} = {valor} fora da faixa esperada (limite {sev}: {limite})"
        acao = ACOES_SUGERIDAS.get(sensor, {}).get(sev, "Inspecionar o ativo.")
        db.registrar_evento(ativo["id"], codigo, sensor, valor, limite, sev,
                            mensagem, acao, status_anterior, novo_status)
        eventos_gerados.append({
            "sensor": sensor, "valor": valor, "limite": limite,
            "severidade": sev, "mensagem": mensagem, "acao_sugerida": acao,
        })
        log.info("%s | %s", codigo, mensagem)

    if novo_status != status_anterior:
        db.update_ativo(codigo, estado_saude=novo_status)

    status_execucao = "sucesso" if not desvios else "parcial"
    db.registrar_execucao(
        "rpa_resposta_anomalia", status_execucao, processados=1, erros=0,
        detalhes={"codigo": codigo, "desvios": len(desvios), "estado_saude": novo_status},
        iniciado_em=inicio
    )

    return {
        "codigo": codigo, "status": "Sucesso",
        "estado_saude_anterior": status_anterior, "estado_saude": novo_status,
        "desvios": eventos_gerados, "leitura": leitura,
    }


def executar_ciclo_monitoramento() -> list:
    """Batch: avalia uma nova leitura para todos os ativos operacionais ('ativo')."""
    ativos = [a for a in db.get_ativos() if a.get("status") == "ativo"]
    resultados = []
    for ativo in ativos:
        resultados.append(avaliar_leitura(ativo["codigo"]))
    return resultados
