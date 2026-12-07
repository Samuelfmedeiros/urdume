---
name: urdume-project
description: Use ao ATIVAR um projeto novo no scaffold urdume — cria os 2 repos git (scaffold rollback + app publicação), testa ambiente e roda secrets-guard. Primeiro comando de qualquer projeto urdume.
---

# URDUME /project — ativação do projeto

Skill de ativação (equivalente ao `/project` do vídeo). Roda UMA vez por projeto.

## O que faz (em ordem)

1. **Confere a estrutura**: existe `<Projeto>/scaffold/` (cópia do urdume) e `<Projeto>/app/`?
   - Se não: instruir `cp -r ~/projetos/ferramentas/urdume/scaffold <Projeto>/scaffold` + `mkdir <Projeto>/app`.
2. **Teste de ambiente** (sem instalar nada sem aval): git presente? `.gitignore.base`
   aplicado no app? harness responde? Registrar resultado no AGENTS.md.
3. **Cria 2 repositórios git locais**:
   - `<Projeto>/scaffold/` → repo do **andaime** (rollback do sistema como um todo).
   - `<Projeto>/app/` → repo da **aplicação** (único que vai pro ar).
   - `git init` + primeiro commit em cada. Nenhum remote configurado aqui.
4. **Secrets-guard** imediato (`urdume-secrets-guard`): varre o app por `.env`, chaves,
   tokens. Achado = remove e avisa ANTES do primeiro commit.
5. **Registra**: ledger (`work-ledger.py open ... --dominio <dominio>`) e memória Yurumi.

## Saída esperada

```
PROJETO <nome> ativado
  repo scaffold: <path> (HEAD inicial)
  repo app:      <path> (HEAD inicial)
  ambiente: git ok / gitignore ok / harness ok
  secrets: 0 achados
  ledger: #<id>
```

## Pitfall

- Remote do app (GitHub) só na skill `urdume-publish` — nunca no `/project`.
- Host sob carga (load > 40): commitar é leve, siga; apenas não rode suites pesadas.