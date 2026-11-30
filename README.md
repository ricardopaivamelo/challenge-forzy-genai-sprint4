# Challenge Forzy — Assistente de manutenção preditiva (GenAI · Sprint 4)

**FIAP · Generative AI & Advanced Nets** — prof. Mateus Azevedo Dalbone de Carvalho · Turma 2TIAPF · 2026

Solução final da disciplina: os modelos das Sprints 2 e 3 (classificador de falhas e baseline/detecção de anomalias)
alimentam o assistente de troubleshooting com RAG construído na disciplina de NLP. O operador pergunta sobre um motor
e recebe o laudo dos modelos ou o trecho do manual do fabricante, sempre com fonte, nível de confiança e trace de
auditoria. A documentação completa está no PDF da entrega (`Forzy_GenAI_Sprint4_Documentacao.pdf`).

| Integrante | RM |
|---|---|
| Nícolas Lemos Ribeiro | 553273 |
| Ricardo de Paiva Melo | 565522 |
| Luis Fernando de Oliveira Salgado | 561401 |
| Pedro Leal Murad | 565460 |
| Murilo de Faria Benhossi | 562358 |
| Jonas Alaf da Silva | 566479 |

> **Dados simulados.** `data/motor.db` (20 motores, 25 h, 1 leitura/min) e a ficha MP-MT063-01 são simulados. Os
> manuais ABB e WEG são reais, resumidos por seção. Nada aqui foi validado com operação real.

## Como funciona

```text
motor.db ─► baseline estatístico (S3) ─► laudo: score, limiar, severidade, sensores dominantes
         └► Random Forest (S2) ───────► falha provável + 2ª hipótese
laudo ─► src/ponte.py ─► alertas no formato do assistente ─► motor_pln (RAG + governança + auditoria)
pergunta sobre estado/anomalia ─► laudo determinístico
pergunta sobre procedimento    ─► trecho do manual do fabricante, com fonte, ou abstenção → revisão humana
```

## Instalação

Python 3.11+ · ~4 GB livres · internet na primeira execução (modelos do Hugging Face, ~2 GB) · só CPU.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.5,<3"   # torch de CPU (menor)
pip install -r requirements.txt
pytest -q                      # 44 testes
```

Nenhuma variável de ambiente é obrigatória. `MOTOR_PLN_AUDIT_KEY` (opcional) fixa a chave de pseudonimização da
auditoria. `OPENAI_API_KEY`/`ANTHROPIC_API_KEY` só servem ao agente legado da S2 e ficam no `.env` (veja `.env.example`).

## Uso

```bash
python -m src.chat_forzy --motor 10 --instante "2026-01-01 18:24"   # atendimento no terminal
python scripts/rodar_cenarios.py                                    # cenários de teste → docs/cenarios_s4.md
python scripts/sensibilidade_baseline.py                            # varredura de hiperparâmetros
python scripts/caso_investigado.py                                  # caso do motor 16
python src/run_sprint3.py                                           # recria modelos e resultados da S3
```

No chat: uma pergunta em português, `laudo`, `decisao TRACE_ID aceitou|rejeitou|escalou` ou `sair`.
Motores: `motor_id` 1 a 20 (no assistente, MT-101 a MT-120). Há manual para ABB (2, 6, 10, 14, 18) e WEG
(4, 8, 12, 16, 20); para Siemens e Toshiba o assistente se abstém nas perguntas documentais.

## Estrutura

```text
├── data/            motor.db + BANCO.pdf (documentação da base)
├── dados_nlp/       manuais, fontes.json, perfis de acesso, conjuntos de avaliação (NLP)
├── src/
│   ├── ponte.py         integração modelos → assistente (Sprint 4)
│   ├── chat_forzy.py    interface de terminal (Sprint 4)
│   ├── agente.py        classificador S2 + agente legado com function calling
│   └── anomaly_*.py     baseline e detecção de anomalias (S3)
├── motor_pln/       assistente RAG da disciplina de NLP (autor: Nícolas Lemos Ribeiro)
├── scripts/         cenários, sensibilidade, caso investigado
├── models/          modelo_falhas.joblib (S2), modelo_anomalias.joblib (S3) e métricas
├── results/         scores auditáveis, eventos, rankings, sensibilidade, cenários
├── figuras/         gráficos das Sprints 2, 3 e 4 e diagramas
├── notebooks/       notebooks executados das Sprints 2 e 3
├── docs/            relatório da S3, demo do agente S2 e transcrição dos cenários S4
├── requisitos/      enunciados das Sprints 2 a 4
└── tests/           testes automatizados
```

## Créditos e histórico

- Sprint 1 (prompts e dados sintéticos): `github.com/ricardopaivamelo/sprint1-genai-motores`
- Sprint 2: o código está incorporado neste repositório (`src/agente.py`, `models/modelo_falhas.joblib`, demo em `docs/`) · Sprint 3: `github.com/ricardopaivamelo/challenge-forzy-genai-sprint3`
- `motor_pln/` vem da entrega de NLP (Sprints 3 e 4) do mesmo grupo, de Nícolas Lemos Ribeiro. A única alteração foi o
  nome da pasta de dados (`dados/` → `dados_nlp/`, em `motor_pln/operacional.py`).

## Limitações principais

Base simulada e curta; limiar calibrado só nesta base; janela de 30 min gera cauda de alerta após a falha; classificador
confunde o início da falha mecânica com desbalanceamento; metade da frota sem manual; sem histórico de manutenção;
confiança do RAG é heurística. Detalhes e prioridades na seção 9 do PDF.
