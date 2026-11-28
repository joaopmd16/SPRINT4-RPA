import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import database as db

# ── Init (roda uma vez, antes de qualquer pagina) ───────────────────────────
if "db_initialized" not in st.session_state:
    db.init_db()
    from utils.mock_data import popular_historico
    ativos = db.get_ativos()
    if ativos:
        leituras = db.get_leituras(ativos[0]["id"], limit=1)
        if not leituras:
            total = popular_historico(horas=48, intervalo_min=10)
            st.session_state["historico_total"] = total
    st.session_state["db_initialized"] = True

# ── Navegacao agrupada por Sprint ────────────────────────────────────────────
pg = st.navigation({
    "Sprint 1": [
        st.Page("pages/0_Sprint1.py", title="Visao Geral", icon="📋"),
    ],
    "Sprint 2": [
        st.Page("pages/0_Home.py",       title="Inicio",              icon="🏭"),
        st.Page("pages/1_Navegacao.py",  title="Navegacao",           icon="🗺️"),
        st.Page("pages/2_Dashboard.py",  title="Dashboard",           icon="📊"),
        st.Page("pages/3_Cadastro.py",   title="Cadastro",            icon="📝"),
        st.Page("pages/4_RPA.py",        title="RPA",                 icon="🤖"),
        st.Page("pages/5_Pipeline.py",   title="Pipeline",            icon="🔗"),
    ],
    "Sprint 3": [
        st.Page("pages/6_Sprint3.py", title="Inteligencia Operacional", icon="🧠"),
    ],
})

st.markdown("""
<style>
[data-testid="stSidebarNav"]::before {
    content: "Digital Twin\\A Planta Industrial";
    white-space: pre;
    display: block;
    font-size: 1.4rem;
    font-weight: 700;
    color: white;
    padding: 1.2rem 1rem 0.8rem 1rem;
    border-bottom: 1px solid rgba(255,255,255,0.2);
    margin-bottom: 0.5rem;
    line-height: 1.6;
}
</style>
""", unsafe_allow_html=True)

pg.run()
