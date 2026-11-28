import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import database as db
from rpa.web_scraper import raspar_dados_tecnicos_motores, carregar_ultimo_scraping
from rpa.anomaly_response import avaliar_leitura, executar_ciclo_monitoramento
import pandas as pd

st.set_page_config(page_title="Sprint 3 - Inteligencia Operacional", page_icon="🧠", layout="wide")
st.title("Sprint 3 — Inteligencia Operacional e Apoio a Decisao")
st.markdown(
    "Pilar 1: robo de **Web Scraping** para enriquecimento tecnico externo. "
    "Pilar 2: motor de regras que gera **alertas**, grava eventos e atualiza o "
    "**estado de saude** dos ativos automaticamente."
)
st.divider()

tab_scraping, tab_eventos, tab_status, tab_hist = st.tabs([
    "Web Scraping",
    "Automacao de Eventos",
    "Estado de Saude dos Ativos",
    "Historico de Eventos",
])

# ── TAB 1: Web Scraping ──────────────────────────────────────────────────────
with tab_scraping:
    st.subheader("RPA: Coleta Externa de Dados Tecnicos")
    st.info(
        "Acessa fontes tecnicas publicas sobre motores de inducao (Wikipedia — "
        "artigos de engenharia) e extrai tabelas estruturadas: comparacao entre "
        "tipos de motor e parametros de circuito. Evidencia gravada em "
        "`data/scraping_dados_tecnicos.json` e `.csv`."
    )

    if st.button("Executar Robo de Scraping", type="primary"):
        with st.spinner("Acessando fontes externas..."):
            resultado = raspar_dados_tecnicos_motores()
        st.success(f"Scraping concluido em {resultado['gerado_em']}")
        for f in resultado["fontes"]:
            (st.success if f["status"] == "ok" else st.error)(f"{f['url']} -> {f['status']}")

    dados = carregar_ultimo_scraping()
    if dados:
        st.markdown(f"**Ultima coleta:** {dados.get('gerado_em', '-')}")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Comparacao de Tipos de Motor**")
            if dados.get("comparacao_tipos_motor"):
                st.dataframe(pd.DataFrame(dados["comparacao_tipos_motor"]),
                            use_container_width=True, hide_index=True)
            else:
                st.warning("Sem dados coletados para esta tabela.")
        with col2:
            st.markdown("**Parametros de Motores de Inducao**")
            if dados.get("parametros_motor_inducao"):
                st.dataframe(pd.DataFrame(dados["parametros_motor_inducao"]),
                            use_container_width=True, hide_index=True)
            else:
                st.warning("Sem dados coletados para esta tabela.")

        csv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "scraping_dados_tecnicos.csv")
        if os.path.exists(csv_path):
            with open(csv_path, "rb") as f:
                st.download_button("Baixar evidencia (CSV)", f, "scraping_dados_tecnicos.csv", "text/csv")
    else:
        st.info("Nenhuma coleta executada ainda nesta sessao.")

# ── TAB 2: Automacao de eventos ──────────────────────────────────────────────
with tab_eventos:
    st.subheader("RPA: Motor de Regras e Registro Automatico de Eventos")
    st.markdown(
        "Coleta uma leitura (mesmo simulador de sensores da Sprint 2), compara "
        "com os limiares tecnicos e, ao detectar desvio, grava o alerta e "
        "atualiza o estado de saude do ativo — sem intervencao manual."
    )

    CENARIOS = {
        "Automatico (sensor real)": None,
        "Forcar Normal":  {"temperatura_c": 65,  "vibracao_mm_s": 2.5, "corrente_pct": 0.88, "tensao_pct": 1.00},
        "Forcar Alerta":  {"temperatura_c": 90,  "vibracao_mm_s": 5.5, "corrente_pct": 1.15, "tensao_pct": 1.07},
        "Forcar Critico": {"temperatura_c": 105, "vibracao_mm_s": 8.0, "corrente_pct": 1.40, "tensao_pct": 1.15},
    }

    def _montar_leitura_cenario(cfg: dict, ativo: dict) -> dict:
        nominal_i = float(ativo.get("corrente_nom") or 100)
        nominal_v = float(ativo.get("tensao_v") or 380)
        return {
            "temperatura_c":  cfg["temperatura_c"],
            "vibracao_mm_s":  cfg["vibracao_mm_s"],
            "corrente_a":     round(nominal_i * cfg["corrente_pct"], 2),
            "tensao_v":       round(nominal_v * cfg["tensao_pct"], 1),
            "rpm":            float(ativo.get("rpm") or 1485),
            "fator_potencia": 0.87,
        }

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Avaliacao Individual**")
        ativos = db.get_ativos()
        cod_av = st.selectbox("Ativo", [a["codigo"] for a in ativos], key="anom_cod")
        cenario = st.selectbox(
            "Cenario",
            list(CENARIOS.keys()),
            key="anom_cenario",
            help="'Automatico' usa o simulador de sensores real (~4% de chance de anomalia por leitura). "
                 "As opcoes 'Forcar' geram uma leitura sintetica so para demonstrar o motor de regras — "
                 "nao substituem a coleta real do ciclo automatico."
        )
        if st.button("Avaliar Leitura Agora", type="primary"):
            ativo_sel = next(a for a in ativos if a["codigo"] == cod_av)
            cfg = CENARIOS[cenario]
            leitura_forcada = _montar_leitura_cenario(cfg, ativo_sel) if cfg else None
            with st.spinner("Coletando e avaliando..."):
                r = avaliar_leitura(cod_av, leitura=leitura_forcada)
            if r["status"] != "Sucesso":
                st.error(r["mensagem"])
            else:
                icone = {"normal": "🟢", "alerta": "🟡", "critico": "🔴"}[r["estado_saude"]]
                st.markdown(f"### {icone} Estado de saude: **{r['estado_saude']}**")
                if r["desvios"]:
                    for d in r["desvios"]:
                        (st.warning if d["severidade"] == "alerta" else st.error)(
                            f"**{d['sensor']}**: {d['mensagem']}\n\nAcao sugerida: {d['acao_sugerida']}"
                        )
                else:
                    st.success("Nenhum desvio detectado. Leitura dentro da faixa esperada.")

    with col2:
        st.markdown("**Ciclo Completo (todos os ativos operacionais)**")
        if st.button("Executar Ciclo de Monitoramento", type="secondary"):
            with st.spinner("Avaliando todos os ativos ativos..."):
                resultados = executar_ciclo_monitoramento()
            criticos = sum(1 for r in resultados if r.get("estado_saude") == "critico")
            alertas  = sum(1 for r in resultados if r.get("estado_saude") == "alerta")
            normais  = sum(1 for r in resultados if r.get("estado_saude") == "normal")
            c1, c2, c3 = st.columns(3)
            c1.metric("🟢 Normal", normais)
            c2.metric("🟡 Alerta", alertas)
            c3.metric("🔴 Critico", criticos)
            tabela = [{"codigo": r["codigo"], "estado_saude": r.get("estado_saude"),
                       "desvios": len(r.get("desvios", []))} for r in resultados]
            st.dataframe(pd.DataFrame(tabela), use_container_width=True, hide_index=True)

# ── TAB 3: Estado de saude ───────────────────────────────────────────────────
with tab_status:
    st.subheader("Estado de Saude dos Ativos (atualizado automaticamente)")
    ativos = db.get_ativos()
    if ativos:
        df = pd.DataFrame(ativos)
        df["estado_saude"] = df.get("estado_saude", "normal").fillna("normal")
        icones = {"normal": "🟢 normal", "alerta": "🟡 alerta", "critico": "🔴 critico"}
        df_view = df[["codigo", "tag", "descricao", "status", "estado_saude"]].copy()
        df_view.columns = ["Codigo", "TAG", "Descricao", "Status Operacional", "Saude"]
        df_view["Saude"] = df_view["Saude"].map(lambda v: icones.get(v, v))
        st.dataframe(df_view, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum ativo cadastrado.")

# ── TAB 4: Historico de eventos ──────────────────────────────────────────────
with tab_hist:
    st.subheader("Log Historico de Eventos (tabela `eventos`)")
    eventos = db.get_eventos(limit=100)
    if eventos:
        df_e = pd.DataFrame(eventos)[[
            "criado_em", "codigo", "sensor", "valor", "limite",
            "severidade", "mensagem", "acao_sugerida", "status_anterior", "status_novo"
        ]]
        df_e.columns = ["Quando", "Codigo", "Sensor", "Valor", "Limite",
                        "Severidade", "Mensagem", "Acao Sugerida", "De", "Para"]
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            f_sev = st.selectbox("Filtrar Severidade", ["Todas", "alerta", "critico"])
        with col_f2:
            f_cod = st.selectbox("Filtrar Ativo", ["Todos"] + sorted(df_e["Codigo"].unique().tolist()))
        df_fil = df_e.copy()
        if f_sev != "Todas":
            df_fil = df_fil[df_fil["Severidade"] == f_sev]
        if f_cod != "Todos":
            df_fil = df_fil[df_fil["Codigo"] == f_cod]
        st.dataframe(df_fil, use_container_width=True, hide_index=True)
        st.download_button("Exportar Eventos (CSV)",
                           df_fil.to_csv(index=False).encode("utf-8"),
                           "log_eventos.csv", "text/csv")
    else:
        st.info("Nenhum evento registrado ainda. Execute o ciclo de monitoramento na aba anterior.")
