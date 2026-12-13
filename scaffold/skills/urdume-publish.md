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

## Publicar o PACOTE urdume no GitHub (visibilidade) — medido 13/12/2026

Caso diferente do app: aqui o produto É o repositório. Antes de qualquer
`gh repo edit --visibility public`, o rodão de 3 checagens (todas medidas
no caso real — run que abriu `Samuelfmedeiros/urdume`):

1. **Segredo no histórico inteiro, não só no HEAD** —
   `gitleaks detect --source . --no-banner` (varre todos os commits;
   o sweep do working tree sozinho nao ve commit antigo com chave ja
   removida).
2. **Sweep de PII/menções** com o padrão LEAK do `critic_check_*`
   (dogfooding: o mesmo regex do gate). Ler cada ocorrência e classificar:
   menção operacional (nome do dono, `~/.hermes/...`, nomes de ferramenta)
   NAO bloqueia; credencial, path de montagem com dado, ou identificador
   de maquina bloqueia. Sem leitura linha a linha, a contagem nao decide.
3. **Licença ANTES de abrir.** Repositório público sem LICENSE tem default
   legal ambígu; se o conteúdo tem valor comercial (skills vendidas),
   LICENSE proprietária all-rights-reserved primeiro, `--visibility public`
   depois. Ordem inversa expõe o material sem proteção declarada.

Fechar (privar) é reversível e barato — `gh repo edit --visibility
private --accept-visibility-change-consequences`; arquivar/remover não
são aplicados sem ordem explícita (exclusão é irreversível = aval).

Prova de fechamento: `gh repo view <repo> --json visibility,isPrivate`
confirmando o estado final.