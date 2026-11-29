"""Sprint 4 — sensibilidade dos hiperparâmetros do baseline estatístico (resposta ao feedback da Sprint 3).

Varre o tamanho da janela, o percentil do limiar e a persistência, sempre com o mesmo protocolo da S3:
limiar calculado só nas janelas normais da validação (motores 3, 8, 13) e métricas no teste (1, 2, 10, 15, 16).
O baseline estatístico não treina parâmetros, então a varredura é barata e não toca no conjunto de teste
para escolher nada: ela só mostra como os resultados mudam com cada escolha.

Saída: results/sensibilidade_baseline.csv e figuras/s4_01_sensibilidade_baseline.png
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.anomaly_data import WindowConfig, prepare_windows  # noqa: E402
from src.anomaly_evaluation import binary_metrics, evaluate_events, extract_fault_events  # noqa: E402
from src.anomaly_models import apply_threshold_and_persistence, statistical_scores  # noqa: E402
from src.data_utils import load_leituras  # noqa: E402

JANELAS = [15, 30, 60]
QUANTIS = [0.95, 0.99, 0.995]
PERSISTENCIAS = [1, 3, 5]


def main() -> pd.DataFrame:
    leituras = load_leituras(join_motores=False)
    linhas = []
    for janela in JANELAS:
        prep = prepare_windows(leituras, window_config=WindowConfig(window_size=janela, guard_size=max(30, janela)))
        meta = prep.metadata.copy()
        meta["statistical_score"] = statistical_scores(prep.sequences)
        validacao = meta["partition"].eq("validation") & meta["train_eligible"].astype(bool)
        teste = meta.loc[meta["partition"].eq("test")].copy()
        eventos = extract_fault_events(leituras.loc[leituras["motor_id"].isin(teste["motor_id"].unique())])
        for q in QUANTIS:
            limiar = float(np.quantile(meta.loc[validacao, "statistical_score"], q))
            m = binary_metrics(teste["y_anomaly"].to_numpy(), teste["statistical_score"].to_numpy(), limiar)
            for p in PERSISTENCIAS:
                alertas, persistente = apply_threshold_and_persistence(
                    teste["statistical_score"].to_numpy(), limiar, teste["motor_id"].to_numpy(), min_consecutive=p)
                t = teste.assign(statistical_alert=alertas, statistical_persistent=persistente)
                _, ev = evaluate_events(eventos, t, "statistical", window_size_minutes=janela)
                linhas.append({
                    "janela_min": janela, "quantil": q, "persistencia": p, "limiar": round(limiar, 4),
                    "precision": round(m["precision"], 3), "recall": round(m["recall"], 3), "f1": round(m["f1"], 3),
                    "pr_auc": round(m["pr_auc"], 3), "fpr": round(m["false_positive_rate"], 3),
                    "eventos_detectados": ev.get("detected_events"), "eventos_total": ev.get("events"),
                    "antecipados": ev.get("anticipated_events"), "lead_mediano_min": ev.get("median_lead_minutes"),
                    "s3_escolhido": janela == 30 and q == 0.99 and p == 3,
                })
    df = pd.DataFrame(linhas)
    (ROOT / "results").mkdir(exist_ok=True)
    df.to_csv(ROOT / "results" / "sensibilidade_baseline.csv", index=False)

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
    base = df[df.persistencia == 3]
    for janela, g in base.groupby("janela_min"):
        axes[0].plot(g.quantil.astype(str), g.f1, "o-", label=f"janela {janela} min")
        axes[1].plot(g.quantil.astype(str), g.fpr, "o-", label=f"janela {janela} min")
    axes[0].set_title("F1 por janela de análise (alerta por janela)")
    axes[1].set_title("Taxa de falso positivo (alerta por janela)")
    for ax in axes[:2]:
        ax.set_xlabel("percentil do limiar na validação")
        ax.legend(fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    pers = df[(df.janela_min == 30) & (df.quantil == 0.99)]
    axes[2].bar(pers.persistencia.astype(str), pers.lead_mediano_min.fillna(0), color="#475569")
    for x, (_, r) in enumerate(pers.iterrows()):
        axes[2].text(x, (r.lead_mediano_min or 0), f"{int(r.eventos_detectados or 0)}/{int(r.eventos_total or 0)}",
                     ha="center", va="bottom" if (r.lead_mediano_min or 0) >= 0 else "top", fontsize=9)
    axes[2].axhline(0, color="#999", lw=0.8)
    axes[2].set_title("Lead mediano por persistência (janela 30, p99)\nrótulo = eventos detectados")
    axes[2].set_xlabel("janelas consecutivas exigidas")
    axes[2].set_ylabel("minutos (positivo = antes do rótulo)")
    axes[2].spines[["top", "right"]].set_visible(False)
    fig.suptitle("Sensibilidade do baseline estatístico (teste: motores 1, 2, 10, 15, 16)", fontsize=11)
    fig.tight_layout()
    fig.savefig(ROOT / "figuras" / "s4_01_sensibilidade_baseline.png", dpi=150, bbox_inches="tight")
    return df


if __name__ == "__main__":
    print(main().to_string(index=False))
