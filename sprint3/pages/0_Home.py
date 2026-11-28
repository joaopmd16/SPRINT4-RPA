import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import database as db
import pandas as pd

st.set_page_config(page_title="Digital Twin — Planta Industrial", page_icon="🏭", layout="wide")

with st.sidebar:
    st.divider()
    ativos_sb = db.get_ativos()
    st.metric("Ativos monitorados", len(ativos_sb))
    st.metric("Operacionais", sum(1 for a in ativos_sb if a["status"] == "ativo"))

st.title("Digital Twin — Visualizacao Operacional")
st.markdown("**Sprint 2** | Continuacao da Sprint 1 (coleta/registro) com navegacao, dashboards e automacao RPA.")
st.divider()

ativos  = db.get_ativos()
plantas = db.get_plantas()
areas   = db.get_areas()
col1, col2, col3, col4 = st.columns(4)
with col1: st.metric("Plantas",        len(plantas))
with col2: st.metric("Areas",          len(areas))
with col3: st.metric("Ativos Totais",  len(ativos))
with col4:
    em_manutencao = sum(1 for a in ativos if a["status"] == "manutencao")
    st.metric("Em Manutencao", em_manutencao)

st.divider()

st.subheader("Ativos Cadastrados")

col_f1, col_f2 = st.columns(2)
with col_f1:
    planta_opts = ["Todas"] + [p["nome"] for p in plantas]
    planta_f = st.selectbox("Filtrar por Planta", planta_opts)
with col_f2:
    status_f = st.selectbox("Filtrar por Status", ["Todos", "ativo", "manutencao", "inativo"])

filtrados = ativos
if planta_f != "Todas":
    filtrados = [a for a in filtrados if a.get("planta_nome") == planta_f]
if status_f != "Todos":
    filtrados = [a for a in filtrados if a["status"] == status_f]

if filtrados:
    df = pd.DataFrame(filtrados)[[
        "codigo", "tag", "descricao", "planta_nome", "area_nome",
        "status", "fabricante", "potencia_kw", "tensao_v", "ip_rating"
    ]].rename(columns={
        "codigo": "Codigo", "tag": "TAG", "descricao": "Descricao",
        "planta_nome": "Planta", "area_nome": "Area", "status": "Status",
        "fabricante": "Fabricante", "potencia_kw": "Pot.(kW)",
        "tensao_v": "Tensao(V)", "ip_rating": "IP"
    })

    icones_st = {"ativo": "🟢 ativo", "manutencao": "🟡 manutencao", "inativo": "🔴 inativo"}
    df["Status"] = df["Status"].map(lambda v: icones_st.get(v, v))
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    st.info("Nenhum ativo encontrado.")

st.divider()
with st.expander("Continuidade com Sprint 1"):
    st.markdown("""
**Base herdada da Sprint 1 (motores.db):**
- Schema: `ativos`, `leituras`, `historico_atualizacoes`, `log_execucoes`
- 3 ativos reais: MTR-001, MTR-002, MTR-003
- +12.000 leituras historicas com deteccao de anomalias
- Hash SHA-256 para idempotencia de insercoes

**Adicionado na Sprint 2:**
- Tabelas `plantas` e `areas` para hierarquia de navegacao
- Colunas `tag`, `area_id`, `latitude`, `longitude`, `localizacao_descricao` em `ativos`
- Interface Streamlit com dashboards e gauges
- RPA de associacao TAG/Localizacao (escreve em `log_execucoes`)
- Pipeline Placa -> OCR -> Cadastro
    """)
