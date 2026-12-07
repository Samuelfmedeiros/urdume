---
name: urdume-fase4-visual
description: Use na FASE 4 do planejador urdume (Visual) — gera os 3 prompts de design (telas no Google Stitch, logo no Nano Banana, spec de UI pro agente) e guarda tudo em docs/design. Design entra como especificação, não como código.
---

# URDUME Fase 4 — VISUAL (design como especificação)

A UI não nasce de código: nasce de **prompt de design**. Saem 3 prompts.

## Prompt 1 — telas (Google Stitch)

```
App para web, <stack de UI da fase 3>. Telas: <lista de telas>.
Personalidade: <adjetivos: ex. sério/premium, leve/divertido>. Paleta: <cores ou "defina">.
Componentes: <ex. cartões arrastáveis, tabela, formulário, tema claro/escuro>.
Entregar todas as telas em uma página (zoom to fit).
```

## Prompt 2 — logo (Nano Banana)

```
Logo para "<nome>", quadrado, fundo transparente, <estilo: minimalista/ousado>,
<referência de forma>. 4 variações.
```

## Prompt 3 — spec de UI pro agente

```
Analise os arquivos em docs/design/ (export do Stitch + logo) e produza a
ESPECIFICAÇÃO DE INTERFACE: telas, componentes, tokens (cor/espaço/tipografia),
estados (vazio/carregando/erro) e tema claro/escuro. Não implemente ainda.
```

## Onde guardar

- `docs/design/stitch-export/` (ZIP exportado do Stitch)
- `docs/design/logo/` (variações do Nano Banana)
- `docs/specs/fase4-visual.md` (saída do prompt 3)

## Pitfall

- ZIP do Stitch: selecionar tudo + "zoom to fit"; alguns nós não exportam — exporters
  apenas os que exportam e anotar o que ficou fora.