---
name: urdume-publish
description: Use para publicar o projeto — rodão secrets-guard final, commita e publica SÓ o repo app (GitHub Pages/servidor). O scaffold nunca sobe. Push pra internet é autorizado por regra do Samuel, mas deploy de produto novo é card dele.
---

# URDUME publish — sobe só o app

## Checklist antes de publicar

1. **Roda secrets-guard** (`urdume-secrets-guard`): 0 achados, ou card pro Samuel.
2. `.gitignore.base` aplicado (`.env`, chaves, `node_modules` fora).
3. Teste guiado da feature principal: veredito ACEITA.
4. README do app preenchido (problema em uma linha, rodar local, teste).
5. **Repo app** commitado; **repo scaffold** fica local (rollback), não sobe.

## Publicar

```bash
cd <Projeto>/app
git remote add origin <url>   # só na primeira vez
git push -u origin <branch>
# GitHub Pages:Settings → Pages → branch (se for o caso)
```

## Regras do ecossistema

- Push/autorização: push livre está autorizado (PUSH-LIVRE-25-11), com registro no ledger.
- **Produto novo à venda (SKU skills-shop, deploy comercial) = card do Samuel.**
- Nada de restart de serviço aqui (SEM-RESTART-AUTO-26-11).