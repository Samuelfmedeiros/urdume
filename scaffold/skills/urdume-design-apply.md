---
name: urdume-design-apply
description: Use depois de exportar telas do Stitch e logo do Nano Banana — lê docs/design/ e converte em especificação de interface formal (telas, componentes, tokens, estados, tema) antes de implementar.
---

# URDUME design-apply — design vira spec de UI

Entrada: `docs/design/stitch-export/` (ZIP do Stitch), `docs/design/logo/` (variações),
saída do prompt 3 da fase 4.

## O que produzir (`docs/specs/fase4-visual.md`)

1. **Telas** — lista final (as que exportaram) + as que ficaram de fora e por quê.
2. **Componentes** — nome, onde aparece, estados (vazio/carregando/erro).
3. **Tokens** — cor, espaço, tipografia, raio, tema claro/escuro (valores concretos).
4. **Logo** — variação escolhida + onde aplica (header, favicon, card).

## Regras

- Spec de UI **não é código**: manda o agente implementar SÓ o que está na spec.
- Se o Stitch não exportou algo, anotar como "fora do export" — não inventar tela nova aqui.
- Tokens viram CSS variables no app (nomes estáveis: `--cor-primaria` etc.).