"""
RPA Module: Web Scraping — Sprint 3 (Pilar 1)

Robo de coleta externa: acessa fontes tecnicas publicas (artigos de
engenharia sobre motores de inducao) e extrai tabelas estruturadas para
complementar os dados de placa dos ativos cadastrados (fabricante,
potencia, corrente nominal). O resultado e persistido em JSON e CSV como
evidencia de execucao e tambem alimenta o motor de regras da Sprint 3
(rpa/anomaly_response.py) com contexto tecnico adicional.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import csv
import json
import logging
import time
from datetime import datetime

import requests
from bs4 import BeautifulSoup

import database as db

log = logging.getLogger("rpa.web_scraper")

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; DigitalTwinRPA/1.0; projeto academico)"}
TIMEOUT_SEGUNDOS = 10
MAX_TENTATIVAS = 2

FONTE_COMPARACAO_MOTORES = "https://en.wikipedia.org/wiki/Electric_motor"
FONTE_PARAMETROS_INDUCAO = "https://en.wikipedia.org/wiki/Induction_motor"

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
JSON_PATH = os.path.join(DATA_DIR, "scraping_dados_tecnicos.json")
CSV_PATH = os.path.join(DATA_DIR, "scraping_dados_tecnicos.csv")


def _buscar_html(url: str) -> str:
    """Baixa uma pagina com retry simples. Levanta excecao se todas as tentativas falharem."""
    ultima_excecao = None
    for tentativa in range(1, MAX_TENTATIVAS + 1):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT_SEGUNDOS)
            resp.raise_for_status()
            return resp.text
        except requests.RequestException as exc:
            ultima_excecao = exc
            log.warning("Tentativa %d/%d falhou para %s: %s", tentativa, MAX_TENTATIVAS, url, exc)
            time.sleep(1)
    raise RuntimeError(f"Falha ao acessar '{url}' apos {MAX_TENTATIVAS} tentativas: {ultima_excecao}")


def _extrair_wikitable(html: str, indice: int) -> list:
    """Retorna as linhas (lista de celulas) da N-esima tabela 'wikitable' da pagina."""
    soup = BeautifulSoup(html, "html.parser")
    tabelas = soup.find_all("table", class_="wikitable")
    if indice >= len(tabelas):
        return []
    linhas = []
    for tr in tabelas[indice].find_all("tr"):
        celulas = [c.get_text(strip=True, separator=" ") for c in tr.find_all(["td", "th"])]
        if celulas:
            linhas.append(celulas)
    return linhas


def _extrair_comparacao_tipos_motor(html: str) -> list:
    """Tabela 'Comparison of motor types': tipo / vantagens / desvantagens / aplicacao tipica."""
    linhas = _extrair_wikitable(html, indice=1)
    registros = []
    for linha in linhas:
        cabecalho = " ".join(linha).lower()
        if "advantages" in cabecalho or "disadvantages" in cabecalho:
            continue  # linha de titulo/cabecalho de secao
        if len(linha) >= 4:
            registros.append({
                "tipo_motor":       linha[0],
                "vantagens":        linha[1],
                "desvantagens":     linha[2],
                "aplicacao_tipica": linha[3],
            })
    return registros


def _extrair_parametros_motor_inducao(html: str) -> list:
    """Tabela de definicoes de parametros de circuito (simbolo / descricao / unidade)."""
    linhas = _extrair_wikitable(html, indice=0)
    registros = []
    for linha in linhas:
        if len(linha) >= 3:
            registros.append({
                "simbolo":   linha[0],
                "descricao": linha[1],
                "unidade":   linha[-1],
            })
    return registros


def raspar_dados_tecnicos_motores() -> dict:
    """
    Executa o robo de scraping ponta a ponta:
    acessa as fontes -> extrai as tabelas -> grava JSON/CSV -> registra log_execucoes.
    Nunca lanca excecao para o chamador: falhas por fonte sao isoladas e
    reportadas no proprio resultado, garantindo execucao robusta (RPA).
    """
    inicio = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    resultado = {
        "gerado_em": inicio,
        "fontes": [],
        "comparacao_tipos_motor": [],
        "parametros_motor_inducao": [],
    }
    erros = 0

    try:
        html = _buscar_html(FONTE_COMPARACAO_MOTORES)
        resultado["comparacao_tipos_motor"] = _extrair_comparacao_tipos_motor(html)
        resultado["fontes"].append({"url": FONTE_COMPARACAO_MOTORES, "status": "ok",
                                     "registros": len(resultado["comparacao_tipos_motor"])})
    except Exception as exc:
        log.error("Falha ao raspar %s: %s", FONTE_COMPARACAO_MOTORES, exc)
        resultado["fontes"].append({"url": FONTE_COMPARACAO_MOTORES, "status": f"erro: {exc}"})
        erros += 1

    try:
        html = _buscar_html(FONTE_PARAMETROS_INDUCAO)
        resultado["parametros_motor_inducao"] = _extrair_parametros_motor_inducao(html)
        resultado["fontes"].append({"url": FONTE_PARAMETROS_INDUCAO, "status": "ok",
                                     "registros": len(resultado["parametros_motor_inducao"])})
    except Exception as exc:
        log.error("Falha ao raspar %s: %s", FONTE_PARAMETROS_INDUCAO, exc)
        resultado["fontes"].append({"url": FONTE_PARAMETROS_INDUCAO, "status": f"erro: {exc}"})
        erros += 1

    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(resultado, f, ensure_ascii=False, indent=2)

        with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["categoria", "campo_1", "campo_2", "campo_3", "campo_4"])
            for r in resultado["comparacao_tipos_motor"]:
                writer.writerow(["comparacao_tipos_motor", r["tipo_motor"], r["vantagens"],
                                  r["desvantagens"], r["aplicacao_tipica"]])
            for r in resultado["parametros_motor_inducao"]:
                writer.writerow(["parametros_motor_inducao", r["simbolo"], r["descricao"],
                                  r["unidade"], ""])
    except OSError as exc:
        log.error("Falha ao gravar evidencias de scraping em disco: %s", exc)
        erros += 1

    total_registros = len(resultado["comparacao_tipos_motor"]) + len(resultado["parametros_motor_inducao"])
    if erros == 0:
        status_geral = "sucesso"
    elif erros < len(resultado["fontes"]) + 1:
        status_geral = "parcial"
    else:
        status_geral = "erro"

    db.registrar_execucao(
        "rpa_web_scraping", status_geral,
        processados=total_registros, erros=erros,
        detalhes={"fontes": resultado["fontes"]}, iniciado_em=inicio
    )
    log.info("Scraping finalizado: %s | %d registros | %d erro(s)", status_geral, total_registros, erros)
    return resultado


def carregar_ultimo_scraping() -> dict:
    """Le a ultima evidencia de scraping persistida em disco (data/scraping_dados_tecnicos.json)."""
    if not os.path.exists(JSON_PATH):
        return {}
    try:
        with open(JSON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        log.error("Falha ao ler evidencia de scraping: %s", exc)
        return {}
