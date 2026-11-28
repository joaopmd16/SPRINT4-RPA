::capa Documentação Final – RPA | AI for Robotic Process Automation · Sprint 4;Digital Twin Forzy: evolução e consolidação da solução | Arthur Baptista dos Santos – RM 565346;João Pedro de Moura Dutra Franco – RM 561738;Nelson Félix Neto – RM 565603 | 2º semestre de 2026

# Sumário

1. Documentação final do projeto
2. Comparativo de evolução (Sprint 3 → apresentação final)
3. Resultados e diferenciais
4. Pendências e melhorias futuras
5. Referências e repositórios

# 1. Documentação final do projeto

## 1.1 Objetivo

O projeto é um **Digital Twin** para o monitoramento de motores e bombas da Forzy. A parte de RPA cuida de automatizar as tarefas repetitivas em volta desse monitoramento, que antes alguém teria que fazer à mão:

- cadastrar ativos a partir da foto da plaqueta do motor;
- associar TAG e localização a cada ativo;
- coletar as leituras dos sensores e gravar no banco;
- buscar dados técnicos externos (web scraping);
- reagir quando aparece uma anomalia: gerar o alerta, registrar o evento, atualizar o status do ativo e abrir a Ordem de Serviço.

## 1.2 Tecnologias

| Camada | Sprint 3 | Versão final |
|---|---|---|
| Interface | Streamlit (Python) | HTML + CSS + JavaScript puro (IMS Forzy), com deploy na Vercel |
| Robôs RPA | Python (`rpa/*.py`) | Python (robôs da Sprint 3 e `daily_bridge.py`) + JavaScript (RPA, Pipeline e Copiloto no navegador) |
| Banco | SQLite (`motores.db`) | SQLite (robôs Python) + `localStorage` (painel web) |
| Coleta externa | `requests` + `BeautifulSoup` (Wikipedia) | Igual, mais a API Forzy Cloud (S1/S2) e o ESP32 |
| IA | – | OCR de plaqueta com `gpt-4o-mini` (visão) + autoencoder de anomalia |
| Agendamento | Botão na tela | Agendador de Tarefas do Windows (`daily_bridge.py`) |

## 1.3 Arquitetura final

![Arquitetura final: fontes, robôs RPA, log/auditoria e painel](evidencias/arquitetura_rpa.png)

Cada robô grava o que fez num **log de execução** (status, quantidade processada, erros e horário). No painel final, as ações importantes também entram numa **trilha de auditoria** (`forzy-audit.js`), que pode ser exportada em CSV na tela de Governança.

\pagebreak

# 2. Comparativo de evolução (Sprint 3 → apresentação final)

A Sprint 3 foi entregue em 20/08/2026 (pasta `sprint3/`). A versão final está na pasta `sistema_final/`, com as mudanças feitas de 24/08 a 24/10/2026.

| Automação / aspecto | Sprint 3 | Versão final | Evidência |
|---|---|---|---|
| **Cadastro pela plaqueta** | OCR **simulado**: o texto da placa era gerado pelo código | OCR **de verdade** com IA (`gpt-4o-mini` visão). A foto vira campos preenchidos (TAG, fabricante, kW, V, A, IP, RPM…) e o usuário confirma antes de gravar | `gestao.js` (Pipeline), `cadastro.js`; commit 27/08 |
| **Coleta de leituras** | Sensor simulado (`SimuladorSensorIoT`) acionado por botão | 5 fontes: dataset real, ESP32 ao vivo, Forzy Cloud, ativo cadastrado e simulado. Novo robô **`daily_bridge.py`**, feito para rodar pelo Agendador do Windows de hora em hora | `daily_bridge.py`, `dados/forzy_cloud_log.csv` |
| **Detecção de anomalia** | Só limites fixos (ISO 10816 e NEMA MG-1) | Limites ISO 10816 + alarmes ISA‑18.2 com histerese + **autoencoder** (rede neural) que pega combinações estranhas | `modelo.js`, `treinar_modelo.py`; commit 07/09 |
| **Resposta à anomalia** | Gravava o evento e mudava o status | Além disso: **alerta crítico em tela cheia** para o operador e alarmes no sininho | `alerta-critico.js`, `topbar.js`; commit 06/09 |
| **Ordem de Serviço** | Não tinha | **Copiloto de Manutenção**: monta o diagnóstico (modo de falha, causa provável, evidências, peças e ações) e gera a **OS numerada**, que pode ser copiada ou salva em PDF | `copiloto.js`; commit 27/08 |
| **Rastreabilidade** | Log de execução no SQLite | Log + **trilha de auditoria** exportável e tela de **Governança** (KPIs, métricas do modelo, auditoria) | `forzy-audit.js`, `governanca.js` |
| **Cadastro em massa** | Formulário um por um | Cadastro por **endpoint ou CSV** | `cadastro.js`; commit 29/09 |
| **Escala** | 4 ativos | **Fábrica com 6 setores e 3 motores cada** (18 motores), com seletor Fábrica > Setor > Motor | `fabrica.js`; commit 24/10 |
| **Perfis** | Um só | **Operador** (tela simples, só a OS) e **Analista** (tudo) | `auth.js`, `perfil.js`; commit 06/09 |
| **Web scraping** | Wikipedia: 14 tipos de motor + 34 parâmetros, com 2 tentativas por fonte | Sem mudança (continua no módulo Python) | `rpa/web_scraper.py` |

**O que não evoluiu:** o web scraping continuou igual ao da Sprint 3. Preferimos investir no OCR com IA e no Copiloto, que tinham mais impacto para o usuário.

\pagebreak

# 3. Resultados e diferenciais

## 3.1 Testes realizados nesta sprint

Nesta sprint não criamos código novo de produto. Para ter evidência de que os robôs funcionam, escrevemos **8 testes automáticos** (`testes/test_rpa.py`) e rodamos contra o código da Sprint 3, usando uma cópia do banco.

| Teste | Resultado |
|---|---|
| Leitura normal não gera evento | ✔ passou |
| Vibração de 9 mm/s → status **crítico** + evento gravado + ativo atualizado no banco | ✔ passou |
| Temperatura de 90 °C → status **alerta** | ✔ passou |
| Ativo que não existe → erro tratado (o robô não quebra) | ✔ passou |
| Ciclo completo em todos os ativos | ✔ passou |
| Validação de TAG vazia | ✔ passou |
| Normalização de potência ("7,5 kW" → 7.5) | ✔ passou |
| Leitura do último scraping salvo | ✔ passou |

**Resultado: 8 de 8 testes passando, em 0,27 s.**

## 3.2 Robô de resposta a anomalias em funcionamento

Rodamos o ciclo de monitoramento **20 vezes nos 4 ativos**, o que dá 80 avaliações. O banco já tinha o histórico da Sprint 3 (53 eventos e 310 execuções). Depois das 20 rodadas:

- **80 novas execuções** registradas no log, todas com status `sucesso` ou `parcial` (parcial quer dizer que achou um desvio) e **nenhuma falha**;
- **15 eventos novos** gravados automaticamente, cada um com sensor, valor, limite, severidade e ação sugerida;
- 4 vezes o ativo passou para **crítico**, sempre com o status atualizado no banco, sem ninguém mexer.

![Estados de saúde e eventos gravados pelo robô (inclui o histórico da Sprint 3)](evidencias/fig_ciclo_anomalias.png)

## 3.3 Robô agendado de coleta (Forzy Cloud)

O log do `daily_bridge.py` (`forzy_cloud_log.csv`) tem **205 execuções** e **410 leituras** (S1 e S2), com **0 erros**:

- **24/08 e 27/08:** primeiro teste às 22:00 do dia 24 e, no dia 27, execuções pelo Agendador do Windows de hora em hora (16:03, 17:03 e 18:03);
- **06/09:** uma sessão seguida das 18:54 às 20:47, com uma leitura a cada ~35 s, que rodamos para juntar mais dados antes da entrega.

Depois disso o agendamento não ficou ligado, porque depende de o PC estar ligado. Isso está registrado nas limitações (seção 4.2).

![Execuções por dia do robô agendado](evidencias/fig_robo_agendado.png)

## 3.4 Web scraping

Na execução da Sprint 3 (20/08), o robô extraiu **14 linhas** de comparação de tipos de motor e **34 parâmetros** de motor de indução de 2 páginas, e salvou tudo em JSON e CSV. Nesta sprint, rodamos de novo num ambiente sem acesso à Wikipedia: o robô tentou 2 vezes cada fonte, registrou o erro e **não travou o sistema**. Isso mostra que o tratamento de erro funciona.

## 3.5 Benefícios

| Tarefa | Antes (manual) | Com o RPA |
|---|---|---|
| Cadastrar um motor | Digitar uns 10 campos da plaqueta | Tirar uma foto e conferir |
| Acompanhar a Forzy Cloud | Abrir o painel e anotar | Robô agendado grava sozinho |
| Reagir a uma vibração alta | Alguém perceber, avisar e abrir a OS | Evento + status + alerta + OS em segundos |
| Saber o que aconteceu | Perguntar para a equipe | Log de execução + trilha de auditoria |

## 3.6 Diferenciais

- **O ciclo é fechado:** sensor → detecção → evento → status → alerta → Ordem de Serviço, sem passo manual no meio.
- **RPA junto com IA:** OCR com modelo de visão no cadastro e uma rede neural na detecção, em vez de só regras fixas.
- **Baseado em norma:** os limites seguem a ISO 10816, a NEMA MG-1 e a ISA‑18.2 (gestão de alarmes, com histerese para não ficar piscando).
- **Pensado para o operador:** o perfil Operador vê só o que precisa (a OS), sem jargão técnico.
- **Rastreável:** cada robô deixa log, e as ações importantes entram na auditoria.

## 3.7 Telas do sistema final

As capturas abaixo são da versão final do IMS Forzy (a mesma publicada em forzy.vercel.app), tiradas com o usuário de demonstração.

![Copiloto de Manutenção: Ordem de Serviço gerada automaticamente (OS-2026-0001, prioridade P1)](evidencias/tela_os.png)

![Tela RPA: robô de coleta executado em 8 ativos (20 processados, 0 erros)](evidencias/tela_rpa_coleta.png)

![Log de execuções dos robôs (coleta, carga da fábrica e do dataset)](evidencias/tela_rpa_log.png)

![Tela Pipeline: execução completa, mapeamento de ativos e OCR com IA](evidencias/tela_pipeline.png)

\pagebreak

# 4. Pendências e melhorias futuras

## 4.1 Funcionalidades pendentes

| Pendência | Motivo |
|---|---|
| Os robôs Python e o painel web **não usam o mesmo banco** (SQLite x `localStorage`) | Na migração do Streamlit para HTML/JS ficamos sem backend próprio. Priorizamos a interface e deixamos a unificação para depois |
| **OS não é enviada** para um sistema de manutenção (e-mail, ERP) | Não tínhamos acesso a um sistema da Forzy para integrar |
| Web scraping de **fabricantes reais** (catálogos WEG, por exemplo) | Os sites usam muito JavaScript e mudam com frequência. Ficamos com a Wikipedia, que é mais estável |
| Diagnóstico desenhado **em cima do modelo 3D** | Hoje tem só um link do 3D para o Diagnóstico. Ficou fora do escopo |

## 4.2 Limitações

- O `daily_bridge.py` depende de um PC ligado com o Agendador do Windows.
- O OCR depende de uma chave da OpenAI (`config.js`, que fica fora do Git) e de internet.
- Os usuários e o histórico do painel ficam no navegador: cada máquina tem os seus.
- Boa parte dos testes do robô de anomalias usa o sensor simulado.

## 4.3 Melhorias futuras

1. **Backend único** (FastAPI + PostgreSQL) para os robôs Python e o painel web gravarem no mesmo lugar.
2. **Orquestrador de verdade** (Airflow, Prefect ou UiPath Orchestrator) no lugar do Agendador do Windows, com retentativa e painel de execuções.
3. **Enviar a OS automaticamente** por e-mail ou Teams, ou integrar com um CMMS (sistema de manutenção).
4. **Scraping de catálogos de fabricantes** com Playwright, para completar os dados técnicos a partir do modelo do motor.
5. **Ir Além (proposta factível):** um "robô de fechamento de turno" que, a cada fim de turno, junta os eventos, as OS abertas e as leituras e manda um relatório em PDF para o supervisor. Ele reaproveitaria o log, a auditoria e a exportação de PDF que já existem.

# 5. Referências e repositórios

- Sprint 3 (código, banco e vídeo `SPRINT 3 VIDEO.mp4`): pasta `sprint3/` deste repositório.
- Versão final do sistema (IMS Forzy): pasta `sistema_final/` deste repositório.
- Testes e evidências desta sprint: pastas `testes/` e `evidencias/` desta entrega.
- ISO 10816-3 – Vibração mecânica. NEMA MG-1 – Motors and Generators. ANSI/ISA-18.2-2016 – Management of Alarm Systems.
- Documentação: Streamlit, BeautifulSoup, OpenAI API (visão).
