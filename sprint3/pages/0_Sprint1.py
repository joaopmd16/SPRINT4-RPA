import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import database as db

st.set_page_config(page_title="Sprint 1 - Monitoramento Preditivo", page_icon="📋", layout="wide")
st.title("Sprint 1 — Automacao Inicial de Coleta, Registro e Atualizacao")
st.markdown(
    "**Monitoramento Preditivo de Motores Eletricos Industriais.** "
    "Executada originalmente em notebook (Google Colab), sem interface web propria "
    "— a base gerada (`motores.db`) e a fundacao de todo o Digital Twin das sprints seguintes."
)
st.divider()

col1, col2 = st.columns(2)
with col1:
    st.subheader("Componentes da Automacao")
    st.markdown("""
- **`SimuladorSensorIoT`** — coleta simulada de sensores (ruido gaussiano + anomalias)
- **`ler_csv()`** — ingestao de fonte legada (CSV)
- **`PipelineTransformacao`** — validacao de limites fisicos e deteccao de anomalias
- **`RepositorioAtivos`** — persistencia no SQLite com idempotencia (hash SHA-256)
- **Scheduler batch** — ciclos periodicos com retry
    """)
with col2:
    st.subheader("Entregaveis")
    st.markdown("""
- `motores.db` — schema `ativos`, `leituras`, `historico_atualizacoes`, `log_execucoes`
- `Sprint1_Motores_Eletricos.ipynb` — notebook executavel (Colab)
- `documento_tecnico_sprint1.md` — arquitetura e justificativas tecnicas
- `evidencias_sprint1.zip` — pacote de evidencias de execucao
    """)

st.divider()
st.subheader("Estado Atual da Base (herdada pelas Sprints 2 e 3)")

ativos = db.get_ativos()
logs   = db.get_log_execucoes(limit=1000)
col_a, col_b, col_c = st.columns(3)
with col_a: st.metric("Ativos na base", len(ativos))
with col_b: st.metric("Execucoes registradas", len(logs))
with col_c: st.metric("Ativos operacionais", sum(1 for a in ativos if a["status"] == "ativo"))

st.info(
    "Os arquivos originais desta sprint (notebook, banco `.db`, video e documento tecnico) "
    "ficam em `SPRINT 1/` na raiz do repositorio."
)
