---
name: urdume-fase2-regras
description: Use na FASE 2 do planejador urdume (Regras) — define regras de negócio e escopo (dentro/fora) e gera prompt pronto. Regras explícitas impedem a IA de inventar comportamento.
---

# URDUME Fase 2 — REGRAS (escopo e comportamento)

Com a fase 1 aceita, defina as regras. Regra ambígua = token gasto depois
quando a IA decidir errado e você pedir de novo.

## Perguntas

1. **Regras de negócio** — o que o sistema SEMPRE faz? o que NUNCA faz?
2. **Dentro do escopo** — liste o que entra (features).
3. **Fora do escopo** — liste o que NÃO entra (explícito — evita escopo crescendo sozinho).
4. **Casos extremos** — o que acontece quando X falha? (erro, vazio, simultâneo)
5. **Permissões** — quem pode fazer o quê?

## Saída — prompt pronto

```
REGRAS DO PROJETO (fase 2)

Regras sempre:
  - <...>
Regras nunca:
  - <...>
Dentro do escopo: <lista>
Fora do escopo: <lista>
Casos extremos:
  - <situação> -> <comportamento esperado>
Permissões: <quem faz o quê>

TAREFA: valide se essas regras são suficientes para implementar sem me perguntar
nada. Se faltar regra, pergunte AGORA (lista numerada). Não escreva código.
```

Gravar em `docs/specs/fase2-regras.md`.