"""Executa os cenários de teste do assistente integrado e grava as evidências.

Saídas: results/cenarios_s4.json (estruturado) e docs/cenarios_s4.md (transcrição legível).
Uso: python scripts/rodar_cenarios.py
"""

from __future__ import annotations

import json
import secrets
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from motor_pln.governanca import AcessoNegado, AuditoriaAssistente  # noqa: E402
from motor_pln.rag import EMBEDDING, LLM, IndiceVetorial, SeletorQwen  # noqa: E402
from src.ponte import criar_assistente  # noqa: E402

SPEC = ROOT / "scripts" / "cenarios_s4.json"
SAIDA_JSON = ROOT / "results" / "cenarios_s4.json"
SAIDA_MD = ROOT / "docs" / "cenarios_s4.md"
AUDITORIA = ROOT / "results" / "auditoria_cenarios.sqlite3"


def _resumo_laudo(l):
    a, d = l["anomalia"], l["diagnostico_s2"]
    return {
        "tag": l["tag"], "fabricante": l["fabricante"], "janela_fim": str(l["janela"]["fim"]),
        "severidade": a["severity"], "score": round(a["anomaly_score"], 3), "limiar": round(a["threshold"], 4),
        "persistente": a["persistent"], "sensores_dominantes": a["dominant_sensors"],
        "falha_prevista_s2": d["classe_prevista"], "probabilidades_s2": d["probabilidades"],
        "rotulo_falha_sintetico": l["rotulo_falha_sintetico"],
    }


def main():
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    t0 = time.time()
    indice = IndiceVetorial()
    seletor = SeletorQwen()
    carga = time.time() - t0
    if AUDITORIA.exists():
        AUDITORIA.unlink()
    auditoria = AuditoriaAssistente(str(AUDITORIA), secrets.token_bytes(32))
    resultados = []
    for c in spec["cenarios"]:
        registro = {k: c[k] for k in ("id", "titulo", "categoria_enunciado", "motor_id", "instante", "perfil")}
        try:
            chat = criar_assistente(indice, seletor, c["motor_id"], c["instante"], auditoria=auditoria, perfil=c["perfil"])
        except AcessoNegado as erro:
            registro["erro_acesso"] = str(erro)
            resultados.append(registro)
            continue
        registro["laudo"] = _resumo_laudo(chat.laudo)
        registro["alertas_repassados"] = chat.estado["alertas"]
        registro["turnos"] = []
        for turno in c["turnos"]:
            t = time.time()
            r = chat.perguntar(turno["pergunta"])
            registro["turnos"].append({
                "pergunta": turno["pergunta"], "esperado": turno["esperado"],
                "obtido": r.formatar(), "tipo": r.tipo, "confianca": r.confianca, "motivo": r.motivo,
                "passagem": r.passagem.id if r.passagem else None,
                "recuperados": [{"id": p.chunk.id, "semantico": round(p.semantico, 3), "nota": round(p.nota, 3)}
                                for p in r.recuperados],
                "fontes_motivadoras": list(r.fontes_motivadoras), "trace_id": r.trace_id,
                "segundos": round(time.time() - t, 2),
            })
        resultados.append(registro)
    auditoria.close()
    meta = {"executado_em": datetime.now().isoformat(timespec="seconds"), "modelo_embeddings": EMBEDDING,
            "modelo_llm": LLM, "segundos_carga_modelos": round(carga, 1), "auditoria": AUDITORIA.name}
    SAIDA_JSON.write_text(json.dumps({"meta": meta, "cenarios": resultados}, ensure_ascii=False, indent=2,
                                     default=str), encoding="utf-8")
    linhas = [f"# Cenários de teste do assistente integrado\n\nExecutado em {meta['executado_em']} "
              f"(carga dos modelos: {meta['segundos_carga_modelos']} s).\n"]
    for r in resultados:
        linhas.append(f"## {r['id']} — {r['titulo']}\n\nMotor {r['motor_id']} · instante {r['instante']} · perfil "
                      f"`{r['perfil']}`\n")
        if "erro_acesso" in r:
            linhas.append(f"**Acesso negado:** {r['erro_acesso']}\n")
            continue
        linhas.append(f"Laudo: `{json.dumps(r['laudo'], ensure_ascii=False)}`\n")
        for i, t in enumerate(r["turnos"], 1):
            linhas.append(f"### Turno {i}\n\n**Pergunta:** {t['pergunta']}\n\n**Esperado:** {t['esperado']}\n\n"
                          f"**Obtido** (`{t['tipo']}`, confiança {t['confianca']}, {t['segundos']} s):\n\n```text\n"
                          f"{t['obtido']}\n```\n")
    SAIDA_MD.write_text("\n".join(linhas), encoding="utf-8")
    print(f"ok: {SAIDA_JSON.relative_to(ROOT)} e {SAIDA_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
