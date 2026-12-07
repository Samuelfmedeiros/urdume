---
name: urdume-sdd-implement
description: Use para implementar feature a feature seguindo o plano do sdd-plan — uma feature por vez, spec em mãos, commit por feature, sem pular etapa. Modelo leve basta quando a spec está fechada.
---

# URDUME sdd-implement — uma feature por vez

## Regras de ouro

1. **Uma feature por vez** — acabou, testou, commitou. Nada de implementar 5 e testar 0.
2. **Spec em mãos** — a spec da feature fica aberta/colada no contexto. Se a spec
   não cobre um detalhe, PERGUNTE (não invente).
3. **Modelo leve** (`scaffold/config/modelo-alvo.yaml`): spec boa permite modelo
   leve. Erro obscuro 2x no mesmo ponto → escalar um passo e anotar o porquê.
4. **Commit por feature** no repo app: mensagem conventional (`feat:`, `fix:`).
5. **Teste guiado** ao fim de cada feature (skill `urdume-teste-guiado`).

## Prompt pronto

```
IMPLEMENTAR: <feature> (spec: docs/specs/faseN-*.md)

Critérios de aceito (da spec):
  - <...>
Fora do escopo: <lista da fase 2>

Entregar: código no app/ + commit + roteiro de teste (passos numerados).
```