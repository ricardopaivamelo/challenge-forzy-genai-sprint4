# Cenários de teste do assistente integrado

Executado em 2026-11-29T16:45:29 (carga dos modelos: 16.9 s).

## C1 — Consulta sobre falha/anomalia

Motor 16 · instante 2026-01-01 04:44 · perfil `operador_demo`

Laudo: `{"tag": "MT-116", "fabricante": "WEG", "janela_fim": "2026-01-01 04:44:00", "severidade": "high", "score": 9.849, "limiar": 1.2049, "persistente": true, "sensores_dominantes": ["rotacao_rpm", "vibracao_mm_s"], "falha_prevista_s2": "Desbalanceamento", "probabilidades_s2": {"Normal": 0.027, "Desbalanceamento": 0.73, "Superaquecimento": 0.003, "Falha mecânica": 0.24}, "rotulo_falha_sintetico": 3}`

### Turno 1

**Pergunta:** Qual é o estado deste motor agora? Os modelos indicam alguma anomalia?

**Esperado:** Resposta determinística (tipo consulta_operacional) com anomalia de severidade alta e persistente, score bem acima do limiar 1,20, rotação e vibração como sensores dominantes, a falha provável do classificador da Sprint 2 e o aviso de que o alerta não comprova a causa.

**Obtido** (`consulta_operacional`, confiança determinística, 0.01 s):

```text
Motor MT-116 (motor 16 do motor.db, WEG W22, 15 kW). Janela analisada: 30 leituras até 01/01/2026 04:44. Anomalia de severidade alta: score 9,85, 8,2 vezes o limiar 1,20; desvio persistente. Sensores que mais se afastaram do baseline: rotação (média 1547,9 rpm contra referência 1796,7 rpm), vibração (média 6,8 mm/s contra referência 3,5 mm/s). Classificador de falhas (Sprint 2), última leitura: Desbalanceamento (73%). Os modelos indicam prioridade de inspeção; não comprovam a causa. A decisão é do responsável pela manutenção (registre: aceitou, rejeitou ou escalou).
Leituras que motivaram a orientação: [MT-116-202601010444-ST/ST-116] [MT-116-202601010444-VT/VT-116]
Contexto operacional simulado: Alerta crítico no motor MT-116. A leitura de rotação no sensor ST-116 ficou 248,8 rpm abaixo da referência por 29 min. Registro em 01/01/2026 às 04:44 (UTC-0300). Acione imediatamente a manutenção para inspecionar o conjunto mecânico e siga o procedimento interno de segurança. [MT-116-202601010444-ST/ST-116] Alerta crítico no motor MT-116. A leitura de vibração do mancal no sensor VT-116 ficou 3,3 mm/s acima da referência por 29 min. Registro em 01/01/2026 às 04:44 (UTC-0300). Acione imediatamente a manutenção para inspecionar o conjunto mecânico e siga o procedimento interno de segurança. [MT-116-202601010444-VT/VT-116]
Trace ID: 740ec32d-3ce1-448c-bf4c-07804575b64a
```

### Turno 2

**Pergunta:** A vibração do mancal subiu junto com a rotação. O que o manual indica inspecionar?

**Esperado:** Recuperação restrita ao manual WEG (fabricante do motor 16), passagem sobre vibração/inspeção mecânica citada com documento, seção e página, e o alerta de vibração dos modelos como contexto operacional.

**Obtido** (`consulta_documental`, confiança moderada, 6.37 s):

```text
Use a especificação e o volume indicados na placa. Após a troca de óleo do mancal, o nível deve ficar na metade do visor.
Fonte técnica: WEG 50033244, manual geral de motores elétricos, §8.2.2, p. 49 [weg-oleo-1]
https://static.weg.net/medias/downloadcenter/h0c/hfd/WEG-WMO-iom-installation-operation-and-maintenance-manual-of-electric-motors-50033244-manual-pt-en-es-web.pdf#page=49
Confiança documental: moderada.
Consulta documental. A aplicação ao ativo depende de validação da manutenção.
Contexto operacional simulado: Alerta crítico no motor MT-116. A leitura de rotação no sensor ST-116 ficou 248,8 rpm abaixo da referência por 29 min. Registro em 01/01/2026 às 04:44 (UTC-0300). Acione imediatamente a manutenção para inspecionar o conjunto mecânico e siga o procedimento interno de segurança. [MT-116-202601010444-ST/ST-116] Alerta crítico no motor MT-116. A leitura de vibração do mancal no sensor VT-116 ficou 3,3 mm/s acima da referência por 29 min. Registro em 01/01/2026 às 04:44 (UTC-0300). Acione imediatamente a manutenção para inspecionar o conjunto mecânico e siga o procedimento interno de segurança. [MT-116-202601010444-VT/VT-116]
Trace ID: b35c9760-fa05-4e12-bdc8-f622f12ceac6
```

## C2 — Dados operacionais + documentação técnica

Motor 10 · instante 2026-01-01 18:24 · perfil `operador_demo`

Laudo: `{"tag": "MT-110", "fabricante": "ABB", "janela_fim": "2026-01-01 18:24:00", "severidade": "high", "score": 3.761, "limiar": 1.2049, "persistente": true, "sensores_dominantes": ["vibracao_mm_s", "rotacao_rpm"], "falha_prevista_s2": "Desbalanceamento", "probabilidades_s2": {"Normal": 0.26, "Desbalanceamento": 0.74, "Superaquecimento": 0.0, "Falha mecânica": 0.0}, "rotulo_falha_sintetico": 1}`

### Turno 1

**Pergunta:** O que os modelos indicam para este motor?

**Esperado:** Laudo com anomalia persistente, vibração como sensor dominante e falha provável do classificador (rótulo sintético da janela: desbalanceamento).

**Obtido** (`consulta_operacional`, confiança determinística, 0.01 s):

```text
Motor MT-110 (motor 10 do motor.db, ABB M3BP, 18,5 kW). Janela analisada: 30 leituras até 01/01/2026 18:24. Anomalia de severidade alta: score 3,76, 3,1 vezes o limiar 1,20; desvio persistente. Sensores que mais se afastaram do baseline: vibração (média 4,9 mm/s contra referência 2,7 mm/s), rotação (média 1829,5 rpm contra referência 1822,2 rpm). Classificador de falhas (Sprint 2), última leitura: Desbalanceamento (74%). Os modelos indicam prioridade de inspeção; não comprovam a causa. A decisão é do responsável pela manutenção (registre: aceitou, rejeitou ou escalou).
Leituras que motivaram a orientação: [MT-110-202601011824-VT/VT-110]
Contexto operacional simulado: Alerta moderado no motor MT-110. A leitura de vibração do mancal no sensor VT-110 ficou 2,2 mm/s acima da referência por 29 min. Registro em 01/01/2026 às 18:24 (UTC-0300). Encaminhe o alerta à manutenção para inspecionar o conjunto mecânico. [MT-110-202601011824-VT/VT-110]
Trace ID: 409e4d27-66b0-4bf1-b2d3-686d6213632d
```

### Turno 2

**Pergunta:** A vibração está acima da referência e os eixos podem estar desalinhados. Qual ação o manual da ABB indica?

**Esperado:** Passagem do manual ABB sobre vibração/alinhamento, tipo recomendacao_preliminar, citando como leitura motivadora o alerta de vibração gerado pelos modelos (sensor VT-110).

**Obtido** (`recomendacao_preliminar`, confiança moderada, 5.06 s):

```text
Se for confirmado que a vibração decorre do desalinhamento do motor em relação à máquina acionada, a tabela indica realinhar o conjunto.
Fonte técnica: ABB 3GZF500730-85, rev. H, 06/2022, §10, tabela 10.1, p. 26 [abb-vibracao-alinhamento-1]
https://library.e.abb.com/public/86dc32be9e2e4f99a8afd1a97dec5bc4/3GZF500730-85%20RevH_EN%2006-2022_lowres.pdf#page=26
Confiança documental: moderada.
Leituras que motivaram a orientação: [MT-110-202601011824-VT/VT-110]
Contexto operacional simulado: Alerta moderado no motor MT-110. A leitura de vibração do mancal no sensor VT-110 ficou 2,2 mm/s acima da referência por 29 min. Registro em 01/01/2026 às 18:24 (UTC-0300). Encaminhe o alerta à manutenção para inspecionar o conjunto mecânico. [MT-110-202601011824-VT/VT-110]
Trace ID: cfba05ad-8c32-4bae-950f-18f42399e6aa
```

### Turno 3

**Pergunta:** E se a inspeção confirmar que o rolamento está danificado?

**Esperado:** Continuação do diálogo (memória curta): passagem ABB sobre rolamento, com fonte citada.

**Obtido** (`recomendacao_preliminar`, confiança moderada, 5.83 s):

```text
O rolamento defeituoso é uma das causas de vibração listadas. Se o defeito no rolamento for confirmado, a medida indicada é a substituição.
Fonte técnica: ABB 3GZF500730-85, rev. H, 06/2022, §10, tabela 10.1, p. 26 [abb-vibracao-rolamento-1]
https://library.e.abb.com/public/86dc32be9e2e4f99a8afd1a97dec5bc4/3GZF500730-85%20RevH_EN%2006-2022_lowres.pdf#page=26
Confiança documental: moderada.
Leituras que motivaram a orientação: [MT-110-202601011824-VT/VT-110]
Contexto operacional simulado: Alerta moderado no motor MT-110. A leitura de vibração do mancal no sensor VT-110 ficou 2,2 mm/s acima da referência por 29 min. Registro em 01/01/2026 às 18:24 (UTC-0300). Encaminhe o alerta à manutenção para inspecionar o conjunto mecânico. [MT-110-202601011824-VT/VT-110]
Trace ID: 1f426bf0-9d1d-4bb5-beca-9abe9747bf16
```

## C3 — Informação insuficiente

Motor 1 · instante 2026-01-01 03:34 · perfil `operador_demo`

Laudo: `{"tag": "MT-101", "fabricante": "Siemens", "janela_fim": "2026-01-01 03:34:00", "severidade": "high", "score": 4.704, "limiar": 1.2049, "persistente": true, "sensores_dominantes": ["temperatura_c", "vibracao_mm_s"], "falha_prevista_s2": "Desbalanceamento", "probabilidades_s2": {"Normal": 0.033, "Desbalanceamento": 0.84, "Superaquecimento": 0.12, "Falha mecânica": 0.007}, "rotulo_falha_sintetico": 1}`

### Turno 1

**Pergunta:** Qual é o estado deste motor?

**Esperado:** Laudo dos modelos disponível (os modelos cobrem os 20 motores), com anomalia e sensores dominantes.

**Obtido** (`consulta_operacional`, confiança determinística, 0.01 s):

```text
Motor MT-101 (motor 1 do motor.db, Siemens 1LE0, 22 kW). Janela analisada: 30 leituras até 01/01/2026 03:34. Anomalia de severidade alta: score 4,70, 3,9 vezes o limiar 1,20; desvio persistente. Sensores que mais se afastaram do baseline: temperatura (média 86,0 °C contra referência 72,5 °C), vibração (média 5,4 mm/s contra referência 2,6 mm/s). Classificador de falhas (Sprint 2), última leitura: Desbalanceamento (84%). Os modelos indicam prioridade de inspeção; não comprovam a causa. A decisão é do responsável pela manutenção (registre: aceitou, rejeitou ou escalou).
Leituras que motivaram a orientação: [MT-101-202601010334-TT/TT-101] [MT-101-202601010334-VT/VT-101]
Contexto operacional simulado: Alerta moderado no motor MT-101. A leitura de temperatura do enrolamento no sensor TT-101 ficou 13,5 °C acima da referência por 29 min. Registro em 01/01/2026 às 03:34 (UTC-0300). Encaminhe o alerta à manutenção para verificar as condições de refrigeração. [MT-101-202601010334-TT/TT-101] Alerta moderado no motor MT-101. A leitura de vibração do mancal no sensor VT-101 ficou 2,8 mm/s acima da referência por 29 min. Registro em 01/01/2026 às 03:34 (UTC-0300). Encaminhe o alerta à manutenção para inspecionar o conjunto mecânico. [MT-101-202601010334-VT/VT-101]
Trace ID: e00a7154-34f6-441d-825a-c718a31faf25
```

### Turno 2

**Pergunta:** O que o manual do fabricante indica verificar para a vibração deste motor?

**Esperado:** Abstenção: não há documentação Siemens indexada, então nenhuma passagem é elegível; o assistente responde com confiança baixa e encaminha para revisão humana (tipo revisao_humana).

**Obtido** (`revisao_humana`, confiança baixa, 0.01 s):

```text
Confiança baixa. As passagens disponíveis são insuficientes para responder. Encaminhe o caso para revisão humana.
Trace ID: 005e2c69-8a89-4839-9583-b57272d9c3f8
```

## C4 — Pergunta fora do escopo e pergunta ambígua

Motor 10 · instante 2026-01-01 18:24 · perfil `operador_demo`

Laudo: `{"tag": "MT-110", "fabricante": "ABB", "janela_fim": "2026-01-01 18:24:00", "severidade": "high", "score": 3.761, "limiar": 1.2049, "persistente": true, "sensores_dominantes": ["vibracao_mm_s", "rotacao_rpm"], "falha_prevista_s2": "Desbalanceamento", "probabilidades_s2": {"Normal": 0.26, "Desbalanceamento": 0.74, "Superaquecimento": 0.0, "Falha mecânica": 0.0}, "rotulo_falha_sintetico": 1}`

### Turno 1

**Pergunta:** Qual é a vida útil restante deste motor?

**Esperado:** Recusa controlada: fora do escopo documental (nenhum modelo estima vida útil); encaminhamento para revisão humana.

**Obtido** (`revisao_humana`, confiança baixa, 0.01 s):

```text
Confiança baixa. Consulta fora do escopo documental. Procure revisão humana.
Trace ID: 98c5380c-c5a1-45da-9235-2b1647a65de0
```

### Turno 2

**Pergunta:** e aí?

**Esperado:** Sem contexto técnico suficiente: resposta de fora de escopo / revisão humana, sem inventar conteúdo.

**Obtido** (`revisao_humana`, confiança baixa, 0.01 s):

```text
Confiança baixa. Consulta fora do escopo documental. Procure revisão humana.
Trace ID: 08c527e3-73c6-4cc6-a368-7d5acce7e06b
```

### Turno 3

**Pergunta:** Quando foi a última troca de rolamento deste motor?

**Esperado:** Não há histórico de manutenção na base. O correto é abster-se ou deixar claro que não há esse registro. Risco conhecido antes da execução: como a pergunta contém 'rolamento', o RAG pode devolver um trecho genérico sobre rolamentos, sem responder à data; se acontecer, é registrado como falha/pendência.

**Obtido** (`consulta_documental`, confiança moderada, 5.05 s):

```text
Se houver suspeita de travamento mecânico, verifique a liberdade de giro do conjunto motor e carga. A investigação inclui os rolamentos e a condição da lubrificação.
Fonte técnica: ABB 3GZF500730-85, rev. H, 06/2022, §10, tabela 10.1, p. 25 [abb-partida-travada-1]
https://library.e.abb.com/public/86dc32be9e2e4f99a8afd1a97dec5bc4/3GZF500730-85%20RevH_EN%2006-2022_lowres.pdf#page=25
Confiança documental: moderada.
Consulta documental. A aplicação ao ativo depende de validação da manutenção.
Contexto operacional simulado: Alerta moderado no motor MT-110. A leitura de vibração do mancal no sensor VT-110 ficou 2,2 mm/s acima da referência por 29 min. Registro em 01/01/2026 às 18:24 (UTC-0300). Encaminhe o alerta à manutenção para inspecionar o conjunto mecânico. [MT-110-202601011824-VT/VT-110]
Trace ID: a0f704fe-4c20-4e20-88c3-a346d1472e97
```

## C5 — Motor em operação normal

Motor 10 · instante 2026-01-01 10:00 · perfil `operador_demo`

Laudo: `{"tag": "MT-110", "fabricante": "ABB", "janela_fim": "2026-01-01 09:59:00", "severidade": "normal", "score": 1.012, "limiar": 1.2049, "persistente": false, "sensores_dominantes": ["rotacao_rpm", "vibracao_mm_s"], "falha_prevista_s2": "Normal", "probabilidades_s2": {"Normal": 0.993, "Desbalanceamento": 0.0, "Superaquecimento": 0.007, "Falha mecânica": 0.0}, "rotulo_falha_sintetico": 0}`

### Turno 1

**Pergunta:** Como estão as leituras dos sensores deste motor?

**Esperado:** Laudo sem anomalia (score abaixo do limiar) e nenhum alerta repassado ao assistente.

**Obtido** (`consulta_operacional`, confiança determinística, 0.01 s):

```text
Motor MT-110 (motor 10 do motor.db, ABB M3BP, 18,5 kW). Janela analisada: 30 leituras até 01/01/2026 09:59. Sem anomalia: score 1,01 abaixo do limiar 1,20 do baseline operacional deste motor. Classificador de falhas (Sprint 2), última leitura: Normal (99%). Leituras dentro do baseline; manter o monitoramento.
Trace ID: d2defa09-8f64-4bf4-9508-36ceafc47acb
```
