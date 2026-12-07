---
name: urdume-secrets-guard
description: Use ANTES de qualquer commit/push em projeto urdume — varre chaves, tokens, .env e senhas no repo app; acha, remove e avisa. Também usar ao final de cada fase de implementação.
---

# URDUME secrets-guard

Regra do scaffold: **o repo app sobe sem chave nenhuma**. Este guard é o portão.

## Como rodar

```bash
cd <Projeto>/app
grep -rInE "(api[_-]?key|secret|token|passwd|password|BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]{8,})" \
  --include="*" . 2>/dev/null | grep -v node_modules | head -50
ls -la .env* 2>/dev/null
```

## Se achar

1. **Remover do commit** (nunca commitar por cima): `git rm --cached <arquivo>` se já estagiaou.
2. **Mover pra fora do repo**: `.env` com `chmod 600` em local seguro (cofre) ou
   `~/.hermes/state/<projeto>/`.
3. **Avisar** no turno: arquivo, linha (mascarada), tipo de chave.
4. **Se a chave já foi pushada**: card pro Samuel — rotação é decisão dele (custo/conta).
5. **`.env.example`** (sem valores) pode ficar — ele documenta as variáveis.

## Saída

```
SECRETS-GUARD <projeto>: N achados (0 = segue)
  - <arquivo>:<linha> <tipo> [removido|card-pra-Samuel]
```