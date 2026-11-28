# Resumo – Sprint 4 RPA

**Integrantes:** Arthur Baptista dos Santos (RM 565346) · João Pedro de Moura Dutra Franco (RM 561738) · Nelson Félix Neto (RM 565603)

## O que foi feito

- Documentação final do Digital Twin Forzy com foco nos robôs RPA: objetivo, tecnologias e arquitetura final.
- Quadro comparando a Sprint 3 (pasta `sprint3/`) com a versão final (pasta `sistema_final/`). Os principais avanços foram:
  - OCR de plaqueta com IA;
  - Copiloto que gera Ordem de Serviço automática;
  - alerta crítico na tela;
  - autoencoder na detecção de anomalia;
  - trilha de auditoria;
  - cadastro por CSV;
  - fábrica com 18 motores.
- **8 testes automáticos** dos robôs da Sprint 3, todos passando.
- 20 ciclos do robô de anomalias: **80 execuções sem falha** e **15 eventos** gravados automaticamente.
- Análise do log do robô agendado da Forzy Cloud: **205 execuções, 410 leituras e 0 erros**.
- Pendências, limitações e melhorias futuras, incluindo uma proposta "Ir Além" (robô de fechamento de turno).

## Arquivos

| Arquivo | O que é |
|---|---|
| `Sprint4_RPA_Documentacao_Final.pdf` | Entregável principal |
| `documentacao_final_rpa.md` | Mesmo conteúdo em Markdown |
| `testes/test_rpa.py` | Testes automáticos (pytest) |
| `evidencias/` | Gráficos, resultado dos testes e script que gera tudo |
