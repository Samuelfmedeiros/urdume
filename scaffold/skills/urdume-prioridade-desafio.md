---
name: urdume-prioridade-desafio
description: Use antes de implementar qualquer objetivo marcado prioridade alta — o agente questiona a prioridade (alta parece média?) e o dono confirma ou rebaixa, para a ordem de implementação refletir a realidade.
---

# URDUME prioridade-desafio — questionar antes de implementar

Objetivo marcado [alta] na fase 1 não é verdade absoluta. Antes de implementar,
o agente desafia.

## Como

```
Objetivo [alta]: <texto>
Você tem certeza que é alta? Pelas specs, isso parece <média/baixa> porque <razão>.
Mantém alta ou rebaixa?
```

- Dono confirma → segue na ordem.
- Dono rebaixa → reordenar o plano (skill `urdume-sdd-plan`).
- Dono não sabe → tratar como média (nunca deixar implícito).

## Por que existe

Implementar algo "alta" que não era alta = token e tempo gastos na coisa errada.
O desafio custa uma pergunta; o erro custa uma feature.