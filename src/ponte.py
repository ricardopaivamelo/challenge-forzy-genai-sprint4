"""Ponte entre os modelos da GenAI (Sprints 2 e 3) e o assistente RAG de troubleshooting (NLP, Sprint 4).

O assistente da disciplina de NLP (pacote `motor_pln`, autor Nícolas Lemos Ribeiro) foi construído com um
ponto de extensão: a classe `Assistente` recebe um `alerta_provider` e grava na auditoria a `versao_modelo_ml`
que embasou cada resposta. Na entrega original ele lia alertas fictícios de um CSV. Este módulo troca essa
fonte pelos resultados reais dos nossos modelos sobre os 20 motores do `motor.db`:

    motor.db ──► baseline estatístico (S3) ──► laudo (score, limiar, severidade, sensores dominantes)
             └─► Random Forest (S2) ───────► falha provável + 2ª hipótese
    laudo ──► alertas no formato `motor_pln.operacional.Alerta` ──► estado operacional do assistente
    pergunta ──► consulta operacional (laudo, determinística)  OU  RAG nos manuais do fabricante

Premissas (documentadas no relatório):
- o `motor.db` não tem fuso horário; adotamos UTC-3;
- os motores do `motor.db` (7,5 a 22 kW) foram associados à família "baixa tensão" dos manuais;
- vibração e temperatura do `motor.db` foram associadas às medidas "vibração do mancal" e
  "temperatura do enrolamento" usadas pelo assistente.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, field
from datetime import timedelta, timezone
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import pandas as pd

from motor_pln.governanca import Identidade, PoliticaAcesso
from motor_pln.operacional import Alerta, estado_operacional, ler_json
from motor_pln.rag import Assistente, Resposta
from src.agente import prever_falha_motor
from src.anomaly_service import build_agent_payload
from src.data_utils import DB_PATH, FEATURES, TIPOS_FALHA

ROOT = Path(__file__).resolve().parents[1]
SCORES_CSV = ROOT / "results" / "anomaly_scores.csv"
FUSO = timezone(timedelta(hours=-3))
JANELA = 30          # leituras (1/min) por janela — igual à S3
CALIBRACAO = 30      # primeiras leituras de cada motor usadas como referência — igual à S3
FAMILIA = "baixa tensão"
VERSAO_PONTE = "1.0.0"
PERFIL_PADRAO = "operador_demo"

# sensor do motor.db -> (medida no vocabulário do assistente, unidade, tipo de alerta, prefixo do sensor)
MEDIDAS = {
    "vibracao_mm_s": ("vibração do mancal", "mm/s", "mecanico", "VT"),
    "temperatura_c": ("temperatura do enrolamento", "°C", "termico", "TT"),
    "corrente_a": ("corrente de linha", "A", "eletrico", "IT"),
    "rotacao_rpm": ("rotação", "rpm", "mecanico", "ST"),
}
NOMES_SENSOR = {
    "vibracao_mm_s": "vibração", "temperatura_c": "temperatura",
    "corrente_a": "corrente", "rotacao_rpm": "rotação",
}
LIMIAR_DESVIO_ALERTA = 1.0   # sensor só vira alerta se o desvio robusto médio passar de 1 IQR...
FRACAO_DO_MAIOR_DESVIO = 0.5  # ...e se for pelo menos metade do maior desvio da janela
RAZAO_CRITICO = 4.0          # "crítico" = desvio persistente com score >= 4x o limiar
CONFIANCA_2A_HIPOTESE = 0.60  # abaixo disso a 2ª hipótese do RF é mostrada (feedback da S2)


def _num(valor: float, casas: int = 1) -> str:
    return f"{valor:.{casas}f}".replace(".", ",")

CONSULTA_OPERACIONAL = re.compile(
    r"\b(estado|status|anomal|alerta|laudo|diagn[oó]stic|falha prov[aá]vel|score|severidade|"
    r"sensores?|leituras?|o que (os modelos|o modelo) (indica|dizem|diz)|como est[aá])", re.I)
# Perguntas sobre histórico de manutenção: a base não tem ordens de serviço. Sem esta guarda, o RAG devolvia um
# trecho genérico sobre rolamentos (falha encontrada no cenário C4 da 1ª execução, 29/11/2026).
CONSULTA_HISTORICO = re.compile(
    r"\b(quando foi|[úu]ltim[ao] (troca|manuten[çc][ãa]o|interven[çc][ãa]o|inspe[çc][ãa]o|revis[ãa]o)|"
    r"hist[óo]rico de manuten|ordens? de servi[çc]o|j[áa] foi trocad|data da [úu]ltima)", re.I)
MSG_SEM_HISTORICO = ("Confiança baixa. Não há histórico de manutenção (ordens de serviço, trocas de peças) na base "
                     "desta solução. Consulte o sistema de manutenção ou o responsável pelo ativo.")
CONSULTA_DOCUMENTAL = re.compile(
    r"\b(manual|procedimento|como (verificar|corrigir|inspecionar|resolver)|o que (verificar|fazer|inspecionar)|"
    r"indica verificar|recomenda|lubrifica|ventila|alinhamento|rolamento|acoplamento)", re.I)


# ----------------------------------------------------------------------------- dados
def tag(motor_id: int) -> str:
    """Identificação do motor no assistente: MT-1NN (motor_id NN do motor.db)."""
    return f"MT-{100 + int(motor_id)}"


@lru_cache(maxsize=1)
def _leituras() -> pd.DataFrame:
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as con:
        df = pd.read_sql("SELECT * FROM leituras", con, parse_dates=["timestamp"])
    return df.sort_values(["motor_id", "timestamp"]).reset_index(drop=True)


@lru_cache(maxsize=1)
def _motores() -> pd.DataFrame:
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as con:
        return pd.read_sql("SELECT * FROM motores", con).set_index("motor_id")


@lru_cache(maxsize=1)
def _scores() -> pd.DataFrame:
    return pd.read_csv(SCORES_CSV, parse_dates=["timestamp"])


@lru_cache(maxsize=1)
def _referencias() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Mediana e IQR das primeiras 30 leituras de cada motor (mesma calibração da S3)."""
    cal = _leituras().groupby("motor_id").head(CALIBRACAO).groupby("motor_id")[FEATURES]
    mediana = cal.median()
    iqr = (cal.quantile(0.75) - cal.quantile(0.25)).clip(lower=1e-6)
    return mediana, iqr


# ----------------------------------------------------------------------------- laudo
def laudo(motor_id: int, instante) -> dict:
    """Resultado determinístico dos modelos para o motor no instante informado.

    Usa a última janela da S3 que termina até `instante`. O score e o limiar vêm do baseline
    estatístico da S3 (resultados auditáveis em results/anomaly_scores.csv); os desvios por sensor
    são recalculados do motor.db e reproduzem o mesmo score.
    """
    motor_id = int(motor_id)
    if motor_id not in _motores().index:
        raise ValueError(f"motor_id {motor_id} não existe no motor.db")
    instante = pd.Timestamp(instante)
    scores = _scores()
    linha = scores[(scores.motor_id == motor_id) & (scores.timestamp <= instante)]
    if linha.empty:
        raise ValueError("Não há janela completa até esse instante (as janelas começam após 30 leituras).")
    linha = linha.iloc[-1]
    fim = linha.timestamp
    leituras = _leituras()
    janela = leituras[(leituras.motor_id == motor_id) & (leituras.timestamp <= fim)].tail(JANELA)
    mediana, iqr = _referencias()
    desvios = {f: float(((janela[f] - mediana.loc[motor_id, f]).abs() / iqr.loc[motor_id, f]).mean())
               for f in FEATURES}
    if abs(max(desvios.values()) - float(linha.statistical_score)) > 1e-6:
        raise RuntimeError("Desvios recalculados não reproduzem o score da S3.")

    anomalia = build_agent_payload(
        motor_id=motor_id, timestamp=fim, score=float(linha.statistical_score),
        threshold=float(linha.statistical_threshold), persistent=bool(linha.statistical_persistent),
        sensor_errors=desvios,
    )
    ultima = janela.iloc[-1]
    diagnostico = prever_falha_motor(**{f: float(ultima[f]) for f in FEATURES})
    motor = _motores().loc[motor_id]
    return {
        "motor_id": motor_id,
        "tag": tag(motor_id),
        "fabricante": str(motor.fabricante),
        "modelo": str(motor.modelo),
        "potencia_kw": float(motor.potencia_kw),
        "janela": {"inicio": janela.timestamp.iloc[0], "fim": fim, "leituras": len(janela)},
        "anomalia": anomalia,
        "diagnostico_s2": diagnostico,
        "sensores": {
            f: {"referencia": float(mediana.loc[motor_id, f]), "media_janela": float(janela[f].mean()),
                "ultima": float(ultima[f]), "desvio_robusto": round(desvios[f], 3)}
            for f in FEATURES
        },
        "rotulo_falha_sintetico": int(linha.falha),  # só para avaliação; o assistente não usa
    }


def _severidade(anomalia: dict) -> str | None:
    if anomalia["severity"] == "normal":
        return None
    if anomalia["severity"] == "attention":
        return "leve"
    return "critico" if anomalia["persistent"] and anomalia["score_ratio"] >= RAZAO_CRITICO else "moderado"


def alertas(l: dict) -> list[Alerta]:
    """Converte o laudo em alertas no formato do assistente (um por sensor dominante relevante)."""
    severidade = _severidade(l["anomalia"])
    if severidade is None:
        return []
    inicio = l["janela"]["inicio"].to_pydatetime().replace(tzinfo=FUSO)
    fim = l["janela"]["fim"].to_pydatetime().replace(tzinfo=FUSO)
    saida = []
    maior = max(s["desvio_robusto"] for s in l["sensores"].values())
    for sensor in l["anomalia"]["dominant_sensors"]:
        info = l["sensores"][sensor]
        if info["desvio_robusto"] < max(LIMIAR_DESVIO_ALERTA, FRACAO_DO_MAIOR_DESVIO * maior):
            continue
        medida, unidade, tipo, prefixo = MEDIDAS[sensor]
        saida.append(Alerta(
            id=f"{l['tag']}-{fim:%Y%m%d%H%M}-{prefixo}", ativo=l["tag"], sensor=f"{prefixo}-{100 + l['motor_id']}",
            medida=medida, unidade=unidade,
            baseline=Decimal(str(round(info["referencia"], 1))), valor=Decimal(str(round(info["media_janela"], 1))),
            inicio=inicio, fim=fim, severidade=severidade, tipo=tipo, referencia=l["anomalia"]["explanation"],
        ))
    return saida


def texto_laudo(l: dict) -> str:
    """Resposta determinística para consultas sobre estado, anomalia e falha provável."""
    a, d = l["anomalia"], l["diagnostico_s2"]
    fim = l["janela"]["fim"]
    cab = (f"Motor {l['tag']} (motor {l['motor_id']} do motor.db, {l['fabricante']} {l['modelo']}, "
           f"{_num(l['potencia_kw']).replace(',0', '')} kW). Janela analisada: {l['janela']['leituras']} leituras até "
           f"{fim:%d/%m/%Y %H:%M}.")
    if a["severity"] == "normal":
        corpo = (f"Sem anomalia: score {_num(a['anomaly_score'], 2)} abaixo do limiar {_num(a['threshold'], 2)} "
                 "do baseline operacional deste motor.")
        aviso = "Leituras dentro do baseline; manter o monitoramento."
    else:
        sev = {"attention": "atenção", "high": "alta"}[a["severity"]]
        dominantes = ", ".join(
            f"{NOMES_SENSOR[s]} (média {_num(l['sensores'][s]['media_janela'])} {MEDIDAS[s][1]} contra referência "
            f"{_num(l['sensores'][s]['referencia'])} {MEDIDAS[s][1]})" for s in a["dominant_sensors"])
        corpo = (f"Anomalia de severidade {sev}: score {_num(a['anomaly_score'], 2)}, {_num(a['score_ratio'])} vezes "
                 f"o limiar {_num(a['threshold'], 2)}; desvio {'persistente' if a['persistent'] else 'pontual'}. "
                 f"Sensores que mais se afastaram do baseline: {dominantes}.")
        aviso = ("Os modelos indicam prioridade de inspeção; não comprovam a causa. A decisão é do responsável "
                 "pela manutenção (registre: aceitou, rejeitou ou escalou).")
    probs = sorted(d["probabilidades"].items(), key=lambda kv: kv[1], reverse=True)
    diag = f"Classificador de falhas (Sprint 2), última leitura: {probs[0][0]} ({probs[0][1]:.0%})"
    if probs[0][1] < CONFIANCA_2A_HIPOTESE and len(probs) > 1:
        diag += f"; confiança baixa, segunda hipótese: {probs[1][0]} ({probs[1][1]:.0%})"
    return " ".join([cab, corpo, diag + ".", aviso])


# ----------------------------------------------------------------------------- assistente integrado
def cadastro_ativos(l: dict) -> dict:
    """Cadastro do assistente: ativos originais da NLP + o motor do motor.db desta sessão."""
    ativos = dict(ler_json("ativos.json"))
    sev = _severidade(l["anomalia"])
    tipos = sorted({MEDIDAS[s][2] for s in l["anomalia"]["dominant_sensors"]})
    estado = "em operação" if sev is None else f"em operação com alerta ({', '.join(tipos)})"
    ativos[l["tag"]] = {"fabricante": l["fabricante"], "familia": FAMILIA, "estado": estado}
    return ativos


def politica_acesso(tags_extras: list[str]) -> PoliticaAcesso:
    """Política da NLP, estendida para que o perfil de operador veja os motores do motor.db."""
    dados = ler_json("acesso_demo.json")
    perfis = {nome: dict(p) for nome, p in dados["perfis"].items()}
    perfis[PERFIL_PADRAO]["ativos"] = sorted(set(perfis[PERFIL_PADRAO]["ativos"]) | set(tags_extras))
    return PoliticaAcesso({"versao": f"{dados['versao']}+forzy-genai-{VERSAO_PONTE}", "perfis": perfis})


class AssistenteForzy(Assistente):
    """Assistente da NLP alimentado pelos modelos da GenAI em vez do CSV de alertas fictícios."""

    def __init__(self, indice, seletor, motor_id: int, instante, *, identidade, politica, auditoria):
        self.laudo = laudo(motor_id, instante)
        self._cadastro = cadastro_ativos(self.laudo)
        self._instante = self.laudo["janela"]["fim"].to_pydatetime().replace(tzinfo=FUSO)
        limiar = self.laudo["anomalia"]["threshold"]
        super().__init__(
            indice, seletor, self.laudo["tag"], identidade=identidade, politica=politica, auditoria=auditoria,
            alerta_provider=lambda _ativo: alertas(self.laudo), origem_alertas="modelos_genai_s2_s3",
            versao_modelo_ml=f"s3-baseline-estatistico(limiar={limiar:.4f})+s2-random-forest;ponte-{VERSAO_PONTE}",
        )

    def _atualizar_contexto(self):
        # Mesma lógica de motor_pln.rag.Assistente, com o cadastro e o instante desta sessão.
        permissoes = self.politica.autorizar(self.identidade, self.ativo)
        if permissoes == self.permissoes:
            return
        self.historico.clear()
        self.ultima_consulta = ""
        cadastro = self._cadastro[self.ativo]
        if permissoes.telemetria:
            lista = [a for a in self.alerta_provider(self.ativo) if a.ativo == self.ativo]
            self.estado = estado_operacional(self.ativo, lista, instante=self._instante, ativos=self._cadastro)
            self.estado["ausencia_telemetria"] = "sem alertas dos modelos na janela analisada"
            self._medidas_por_fonte = {a.fonte: a.medida for a in lista if a.fonte in self.estado["fontes"]}
        else:
            self.estado = {
                "ativo": self.ativo, "fabricante": cadastro["fabricante"], "familia": cadastro["familia"],
                "estado": "estado operacional sem acesso autorizado", "tipos": [], "alertas": [], "fontes": [],
                "ausencia_telemetria": "indisponível para o perfil",
            }
            self._medidas_por_fonte = {}
        self.permissoes = permissoes

    def perguntar(self, pergunta: str) -> Resposta:
        """Histórico → abstenção; estado/anomalia → laudo dos modelos; demais → RAG da NLP."""
        texto = pergunta or ""
        if CONSULTA_HISTORICO.search(texto):
            self._atualizar_contexto()
            return self._auditar(Resposta(MSG_SEM_HISTORICO, "baixa", [], motivo="historico_ausente",
                                          tipo="revisao_humana"))
        operacional = CONSULTA_OPERACIONAL.search(texto) and not CONSULTA_DOCUMENTAL.search(texto)
        if not operacional:
            return super().perguntar(pergunta)
        self._atualizar_contexto()
        if not self.permissoes.telemetria:
            resposta = Resposta("Este perfil não tem acesso aos dados operacionais do motor. Procure o responsável "
                                "pela manutenção.", "baixa", [], motivo="perfil", tipo="revisao_humana")
        else:
            resposta = Resposta(texto_laudo(self.laudo), "determinística", [], tipo="consulta_operacional",
                                telemetria=" ".join(self.estado["alertas"]),
                                fontes_motivadoras=tuple(self.estado["fontes"]))
        return self._auditar(resposta)

    def _auditar(self, resposta: Resposta) -> Resposta:
        resposta.trace_id = self.auditoria.registrar_resposta(
            self.identidade, self.ativo, resposta.tipo, versao_politica=self.politica.versao,
            versao_assistente=f"ponte-{VERSAO_PONTE}", modelo_llm=None, modelo_embeddings=None,
            versao_base_conhecimento=None, documentos_recuperados=[], trecho_citado=None,
            fontes_operacionais=self.estado["fontes"], fontes_motivadoras=resposta.fontes_motivadoras,
            origem_alertas=self.origem_alertas if self.permissoes.telemetria else None,
            versao_modelo_ml=self.versao_modelo_ml, confianca=resposta.confianca, motivo=resposta.motivo or None,
        )
        return resposta


def criar_assistente(indice, seletor, motor_id: int, instante, *, auditoria, perfil: str = PERFIL_PADRAO,
                     sujeito: str = "usuario-simulado") -> AssistenteForzy:
    politica = politica_acesso([tag(m) for m in _motores().index])
    return AssistenteForzy(indice, seletor, motor_id, instante, identidade=Identidade("demo-local", sujeito, perfil),
                           politica=politica, auditoria=auditoria)


def tipos_falha() -> dict:
    return dict(TIPOS_FALHA)
