---
name: urdume-sdd-plan
description: Use com as 4 fases respondidas — consolida as specs em plano de implementação priorizado (core primeiro) e QUESTIONA prioridades antes de implementar. Gera a ordem de trabalho que o sdd-implement segue.
---

# URDUME sdd-plan — spec → plano de implementação

Entrada: `docs/specs/fase1..4*.md` aceitos. Saída: plano ordenado + prompt pronto.

## Processo

1. **Ler todas as specs** — nada de código sem spec aceita.
2. **Ordenar**: core primeiro (o que faz o sistema existir), depois prioridade
   **alta → média → baixa** da fase 1.
3. **Questionar** (obrigatório): para cada objetivo marcado alta, perguntar
   *"certeza que é alta? parece média"* — o dono confirma ou rebaixa.
4. **Dependências**: feature que depende de outra vem depois; registrar a cadeia.
5. **Prompt pronto**:

```
PLANO DE IMPLEMENTAÇÃO (spec-driven)

Ordem:
  1. <core>: <feature> — spec: faseN-*.md
  2. [alta] <feature> — spec: ...
  ...

TAREFA: confirme a ordem. Se discordar de alguma prioridade, pergunte ANTES.
Depois implemente UMA feature por vez, na ordem, testando cada uma.
```

Gravar em `docs/specs/plano-implementacao.md`.