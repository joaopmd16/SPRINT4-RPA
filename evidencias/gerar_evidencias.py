"""Evidencias RPA (Sprint 4). Uso (de preferencia numa copia do repositorio, pois grava no banco da Sprint 3):
    python evidencias/gerar_evidencias.py   (usa ../sprint3 e ../sistema_final/dados/forzy_cloud_log.csv)
Roda 20 ciclos do robo de resposta a anomalias e resume os eventos + execucoes do robo agendado."""
import sys, os, json, collections
import pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = os.path.dirname(os.path.abspath(__file__))
S3 = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT, "..", "sprint3")
LOG = sys.argv[2] if len(sys.argv) > 2 else os.path.join(OUT, "..", "sistema_final", "dados", "forzy_cloud_log.csv")
sys.path.insert(0, S3); os.chdir(S3)
import database as db; db.init_db()
from rpa.anomaly_response import executar_ciclo_monitoramento
import random; random.seed(7)
import numpy as np; np.random.seed(7)
estados = collections.Counter(); n_exec = 0
for _ in range(20):
    for r in executar_ciclo_monitoramento():
        estados[r["estado_saude"]] += 1; n_exec += 1
ev = pd.DataFrame(db.get_eventos(limit=100000))
log = pd.DataFrame(db.get_log_execucoes(limit=100000))
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
pd.Series(estados).reindex(["normal", "alerta", "critico"]).fillna(0).plot.bar(ax=ax[0], color=["#3a9", "#e9a23b", "#d64545"])
ax[0].set_title(f"Estado de saúde após {n_exec} avaliações (20 ciclos)"); ax[0].tick_params(axis="x", rotation=0)
if len(ev):
    pd.crosstab(ev["sensor"], ev["severidade"]).plot.barh(ax=ax[1], stacked=True, color={"alerta": "#e9a23b", "critico": "#d64545"})
ax[1].set_title(f"Eventos gravados por sensor ({len(ev)} no total)")
fig.tight_layout(); fig.savefig(f"{OUT}/fig_ciclo_anomalias.png", dpi=130)
c = pd.read_csv(LOG, dtype={"timestamp": str})
ts = pd.to_datetime(c["timestamp"].str[:19])
dia = (ts.dt.strftime("%d/%m").value_counts().sort_index() / 2).astype(int)
fig, ax = plt.subplots(figsize=(11, 3.2)); bars = ax.bar(dia.index, dia.values, color="#1f3b63"); ax.set_yscale("log")
for r, v in zip(bars, dia.values): ax.text(r.get_x() + r.get_width() / 2, v * 1.1, str(v), ha="center")
ax.set_title(f"daily_bridge.py: execuções por dia ({int(len(c)/2)} execuções, {len(c)} leituras, {int(c.erro.notna().sum())} erros)")
ax.set_ylabel("execuções (escala log)"); fig.tight_layout(); fig.savefig(f"{OUT}/fig_robo_agendado.png", dpi=130)
res = {"avaliacoes": n_exec, "estados": dict(estados), "eventos": len(ev),
       "eventos_por_severidade": ev["severidade"].value_counts().to_dict() if len(ev) else {},
       "execucoes_log": len(log), "status_log": log["status"].value_counts().to_dict() if len(log) else {},
       "robo_agendado": {"leituras": len(c), "execucoes": int(len(c) / 2), "erros": int(c.erro.notna().sum()),
                          "inicio": c.timestamp.min(), "fim": c.timestamp.max()}}
json.dump(res, open(f"{OUT}/resultado_evidencias.json", "w"), indent=2, ensure_ascii=False, default=str)
print(json.dumps(res, indent=1, ensure_ascii=False, default=str))
