---
name: urdume-teste-guiado
description: Use ao testar feature implementada — protocolo passo a passo com veredito funcionou?/não funcionou? por passo, evidência do que foi testado e registro no AGENTS.md. Teste que o humano conduz.
---

# URDUME teste-guiado — veredito por passo

Feature implementada ≠ feature pronta. O teste é **conduzido por você**, passo a passo.

## Protocolo

1. Agente entrega **passos numerados** (ex.: 1. criar cartão, 2. arrastar, 3. marcar atrasado...).
2. Para cada passo, você responde: **funcionou / não funcionou / não deu para testar**.
3. "Funcionou" em todos → feature aceita, commit + AGENTS.md.
4. "Não funcionou" → volta pro `sdd-implement` só daquele passo (não reimplementa tudo).
5. "Não deu para testar" → ajustar o passo (ou o ambiente) e repetir.

## O que registrar (AGENTS.md)

```
Teste guiado <feature> (<data>):
  1. <passo> — funcionou
  2. <passo> — não funcionou -> <correção> -> funcionou (2a tentativa)
  veredito: ACEITA | CORRIGIDA | REPROVADA
```

## Preguiça? 

Pode pedir pro agente testar por você — ele vai avisar que não recomenda
(quem definiu a regra na fase 2 é você; o teste é a conferência). Se mandar,
registre "teste autoguiado" no AGENTS.md.