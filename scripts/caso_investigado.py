"""Sprint 4 — investigação de um caso concreto (resposta ao feedback da Sprint 3).

Relaciona, na mesma linha do tempo, sensores, score do baseline estatístico, limiar, alertas persistentes,
falhas rotuladas e a previsão do classificador da Sprint 2, para um motor e um intervalo.

Uso: python scripts/caso_investigado.py [motor_id] [inicio] [fim]
Saída: figuras/s4_02_caso_motor<id>.png e results/caso_motor<id>.json
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.agente import prever_falha_motor  # noqa: E402
from src.data_utils import FEATURES  # noqa: E402

CORES_FALHA = {1: ("#f59e0b", "Desbalanceamento"), 2: ("#ef4444", "Superaquecimento"), 3: ("#8b5cf6", "Falha mecânica")}


def main(motor_id: int = 16, inicio: str = "2026-01-01 02:00", fim: str = "2026-01-01 06:30"):
    with sqlite3.connect(f"file:{ROOT / 'data' / 'motor.db'}?mode=ro", uri=True) as con:
        lt = pd.read_sql("SELECT * FROM leituras WHERE motor_id = ?", con, params=(motor_id,), parse_dates=["timestamp"])
    lt = lt[(lt.timestamp >= inicio) & (lt.timestamp <= fim)].reset_index(drop=True)
    sc = pd.read_csv(ROOT / "results" / "anomaly_scores.csv", parse_dates=["timestamp"])
    sc = sc[(sc.motor_id == motor_id) & (sc.timestamp >= inicio) & (sc.timestamp <= fim)]
    ev = pd.read_csv(ROOT / "results" / "event_detections.csv", parse_dates=["start", "end", "first_alert"])
    ev = ev[(ev.model == "statistical") & (ev.motor_id == motor_id) & (ev.end >= inicio) & (ev.start <= fim)]
    lt["rf"] = [prever_falha_motor(**{f: r[f] for f in FEATURES})["codigo"] for _, r in lt.iterrows()]

    fig, axes = plt.subplots(4, 1, figsize=(12, 9), sharex=True, gridspec_kw={"height_ratios": [1, 1, 1.1, 0.45]})
    for ax, pares in zip(axes[:2], [[("rotacao_rpm", "rotação (rpm)", "#1d4ed8"), ("vibracao_mm_s", "vibração (mm/s)", "#059669")],
                                     [("temperatura_c", "temperatura (°C)", "#dc2626"), ("corrente_a", "corrente (A)", "#7c3aed")]]):
        ax2 = ax.twinx()
        for eixo, (col, rot, cor) in zip([ax, ax2], pares):
            eixo.plot(lt.timestamp, lt[col], color=cor, lw=1)
            eixo.set_ylabel(rot, color=cor, fontsize=9)
    axes[2].plot(sc.timestamp, sc.statistical_score, color="#111827", lw=1.2, label="score do baseline (janela 30 min)")
    axes[2].axhline(sc.statistical_threshold.iloc[0], color="#6b7280", ls="--", lw=1, label="limiar p99 da validação")
    p = sc[sc.statistical_persistent]
    axes[2].scatter(p.timestamp, p.statistical_score, s=14, color="#dc2626", zorder=3, label="alerta persistente (3 janelas)")
    axes[2].set_ylabel("score", fontsize=9)
    axes[2].set_yscale("log")
    axes[2].legend(fontsize=8, loc="upper left")
    axes[3].scatter(lt.timestamp, lt.rf, s=4, color="#334155")
    axes[3].set_yticks([0, 1, 2, 3], ["Normal", "Desbal.", "Superaq.", "Mecânica"], fontsize=8)
    axes[3].set_ylabel("RF (S2)", fontsize=9)
    for ax in axes:
        for codigo, (cor, _nome) in CORES_FALHA.items():
            seg = lt[lt.falha == codigo]
            if seg.empty:
                continue
            blocos = (seg.index.to_series().diff() != 1).cumsum()
            for _, b in seg.groupby(blocos):
                ax.axvspan(b.timestamp.iloc[0], b.timestamp.iloc[-1], color=cor, alpha=0.15, lw=0)
        ax.spines[["top"]].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c, alpha=0.3) for c, _ in CORES_FALHA.values()]
    fig.legend(handles, [f"falha rotulada: {n}" for _, n in CORES_FALHA.values()], loc="upper center", ncol=3, fontsize=8,
               bbox_to_anchor=(0.5, 1.0))
    axes[3].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    axes[3].set_xlabel(f"01/01/2026 — motor {motor_id}")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(ROOT / "figuras" / f"s4_02_caso_motor{motor_id}.png", dpi=150, bbox_inches="tight")

    resumo = {
        "motor_id": motor_id, "intervalo": [inicio, fim],
        "eventos": [{"inicio": str(r.start), "fim": str(r.end), "classe_principal": int(r.primary_fault_class),
                     "classes": str(r.fault_classes), "primeiro_alerta": str(r.first_alert), "lead_min": r.lead_minutes,
                     "detectado": bool(r.detected)} for r in ev.itertuples()],
        "rf_durante_falhas": {
            CORES_FALHA[c][1]: lt[lt.falha == c].rf.map({0: "Normal", 1: "Desbalanceamento", 2: "Superaquecimento",
                                                         3: "Falha mecânica"}).value_counts().to_dict()
            for c in CORES_FALHA if (lt.falha == c).any()},
        "janelas_com_alerta_persistente_fora_de_falha": int((sc.statistical_persistent & sc.falha.eq(0)).sum()),
        "janelas_com_alerta_persistente": int(sc.statistical_persistent.sum()),
    }
    (ROOT / "results" / f"caso_motor{motor_id}.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2))
    return resumo


if __name__ == "__main__":
    args = sys.argv[1:]
    print(json.dumps(main(int(args[0]), args[1], args[2]) if len(args) == 3 else main(), ensure_ascii=False, indent=2))
