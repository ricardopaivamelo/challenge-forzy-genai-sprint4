"""Testes da ponte GenAI → assistente (sem carregar embeddings nem LLM)."""

import secrets

import pandas as pd
import pytest

from motor_pln.governanca import AcessoNegado, AuditoriaAssistente
from motor_pln.rag import ABSTENCAO
from src import ponte


class IndiceFalso:
    """Simula o índice: devolve vazio, como acontece para fabricantes sem manual indexado."""

    versao_base = "teste"

    def buscar(self, pergunta, estado, *, documentos_autorizados, k=3):
        return []


def seletor_falso(*_args, **_kwargs):
    raise AssertionError("o seletor não deveria ser chamado nestes testes")


@pytest.fixture()
def auditoria():
    a = AuditoriaAssistente(":memory:", secrets.token_bytes(32))
    yield a
    a.close()


def test_tag_do_motor():
    assert ponte.tag(1) == "MT-101" and ponte.tag(20) == "MT-120"


@pytest.mark.parametrize("motor_id,instante", [(10, "2026-01-01 18:24"), (16, "2026-01-01 04:44"), (3, "2026-01-01 12:00")])
def test_laudo_reproduz_score_da_s3(motor_id, instante):
    l = ponte.laudo(motor_id, instante)
    scores = pd.read_csv(ponte.SCORES_CSV, parse_dates=["timestamp"])
    linha = scores[(scores.motor_id == motor_id) & (scores.timestamp == l["janela"]["fim"])].iloc[0]
    assert l["anomalia"]["anomaly_score"] == pytest.approx(linha.statistical_score)
    assert max(s["desvio_robusto"] for s in l["sensores"].values()) == pytest.approx(linha.statistical_score, abs=1e-3)
    assert l["janela"]["leituras"] == 30


def test_motor_inexistente():
    with pytest.raises(ValueError):
        ponte.laudo(99, "2026-01-01 10:00")


def test_motor_normal_nao_gera_alerta():
    l = ponte.laudo(10, "2026-01-01 10:00")
    assert l["anomalia"]["severity"] == "normal"
    assert ponte.alertas(l) == []


def test_anomalia_gera_alertas_no_formato_do_assistente():
    l = ponte.laudo(10, "2026-01-01 18:24")
    lista = ponte.alertas(l)
    assert lista and all(a.ativo == "MT-110" for a in lista)
    assert any(a.medida == "vibração do mancal" for a in lista)
    assert all(a.fim.utcoffset() is not None for a in lista)


def test_segunda_hipotese_quando_confianca_baixa(monkeypatch):
    l = ponte.laudo(10, "2026-01-01 18:24")
    l["diagnostico_s2"] = {**l["diagnostico_s2"], "probabilidades": {"Normal": 0.45, "Desbalanceamento": 0.40,
                                                                      "Superaquecimento": 0.1, "Falha mecanica": 0.05}}
    texto = ponte.texto_laudo(l)
    assert "segunda hipótese" in texto and "Desbalanceamento" in texto


def test_consulta_operacional_responde_com_laudo_e_audita(auditoria):
    chat = ponte.criar_assistente(IndiceFalso(), seletor_falso, 16, "2026-01-01 04:44", auditoria=auditoria)
    r = chat.perguntar("Qual é o estado deste motor agora?")
    assert r.tipo == "consulta_operacional" and r.trace_id
    assert "Anomalia" in r.texto and "não comprovam a causa" in r.texto


def test_fabricante_sem_manual_abstem_e_escala(auditoria):
    chat = ponte.criar_assistente(IndiceFalso(), seletor_falso, 1, "2026-01-01 03:34", auditoria=auditoria)
    assert chat.estado["fabricante"] == "Siemens"
    r = chat.perguntar("O que o manual indica verificar para a vibração deste motor?")
    assert r.tipo == "revisao_humana" and r.texto == ABSTENCAO


def test_perfil_documental_nao_ve_motores_do_motor_db(auditoria):
    with pytest.raises(AcessoNegado):
        ponte.criar_assistente(IndiceFalso(), seletor_falso, 10, "2026-01-01 18:24", auditoria=auditoria,
                               perfil="consulta_documental_demo")


@pytest.mark.parametrize("pergunta", [
    "Quando foi a última troca de rolamento deste motor?",
    "Qual foi a última manutenção feita?",
    "Mostre as ordens de serviço deste motor.",
])
def test_pergunta_de_historico_abstem_sem_chamar_o_rag(auditoria, pergunta):
    chat = ponte.criar_assistente(IndiceFalso(), seletor_falso, 10, "2026-01-01 18:24", auditoria=auditoria)
    r = chat.perguntar(pergunta)
    assert r.tipo == "revisao_humana" and r.motivo == "historico_ausente" and r.trace_id
