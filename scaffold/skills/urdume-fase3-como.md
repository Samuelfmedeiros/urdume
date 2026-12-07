---
name: urdume-fase3-como
description: Use na FASE 3 do planejador urdume (Como) — decide stack, dados, integrações e deploy, e gera prompt pronto. Decisão técnica explícita evita retrabalho de arquitetura.
---

# URDUME Fase 3 — COMO (arquitetura e stack)

Aqui a decisão técnica é SUA. A IA executa, não escolhe.

## Perguntas

1. **Stack** — linguagem, framework, UI. (preferir o que o ecossistema já usa:
   FastAPI+React/PataPass, Next.js/portifólio, Astro/LifeLog, HTML puro/MVP)
2. **Dados** — o que precisa guardar? Onde? (Postgres/SQLite/nada — arquivo)
3. **Integrações** — serviços externos? (pagamento, auth, API) — com gateway/e borda definidos
4. **Deploy** — onde roda? (GitHub Pages, servidor, túnel) — o repo app sobe, o scaffold não
5. **Restrições** — offline-first? mobile? acessibilidade WCAG AA?

## Saída — prompt pronto

```
ARQUITETURA (fase 3 — como)

Stack: <linguagem/framework/UI>
Dados: <o que guarda, onde, schema inicial se houver>
Integrações: <serviços + como autentica (nunca chave no repo)>
Deploy: <destino do repo app>
Restrições: <offline/mobile/a11y/custo>

TAREFA: proponha a estrutura de pastas do app/ e a ordem de implementação
(core primeiro). Só pastas e ordem — nenhum código ainda.
```

Gravar em `docs/specs/fase3-como.md`.