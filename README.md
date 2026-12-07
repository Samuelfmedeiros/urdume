# URDUME — scaffold do ecossistema Samuel

Scaffold temporário (andaime) para construir software com **spec-driven development** —
a técnica do vídeo *Urdumi / Vibe Code Sensato* (Guanabara), adaptada ao ecossistema Samuel
(OpenCode, work-ledger, Roger, Yurumi).

> O scaffold monta a obra e sai. Sobe só o `app/`. Chave nenhuma vai junto.

## Uso rápido (projeto novo)

```bash
# 1. copia o esqueleto para o projeto
cp -r ~/projetos/ferramentas/urdume/scaffold ~/projetos/<Projeto>/scaffold
mkdir -p ~/projetos/<Projeto>/app

# 2. ativa (skill urdume-project): 2 repos git, teste de ambiente, secrets-guard
#    no agente: /urdume-project

# 3. planeja no planejador (HTML local, sem servidor)
xdg-open ~/projetos/ferramentas/urdume/planejador/urdume-planejador.html
#    responde as 4 fases -> copia o prompt pronto -> cola no agente

# 4. implementa com spec em maos (skills sdd-plan / sdd-implement)
# 5. teste guiado passo a passo (skill teste-guiado)
# 6. publica SÓ o repo app (skill publish)
```

## Estrutura

```
scaffold/skills/    15 skills (.md, formato OpenCode/Claude Code — portátil)
scaffold/templates/ AGENTS.md.base, gitignore.base, README.app.base
scaffold/config/    modelo-alvo.yaml (spec boa permite modelo leve = token baixo)
planejador/          urdume-planejador.html — 4 fases -> prompt + painel de progresso
docs/specs/          especificações aceitas (versionadas)
docs/design/         export Stitch (ZIP) + logo + prompts
```

## Fluxo canônico (7 passos)

| Passo | Skill | Saída |
|-------|-------|-------|
| 1. Ativar | `urdume-project` | repo scaffold (rollback) + repo app (publicação), ambiente testado |
| 2. Por quê | `urdume-fase1-porque` | problema, objetivos priorizados, pessoas, prazo, suposições |
| 3. Regras | `urdume-fase2-regras` | regras de negócio, dentro/fora do escopo |
| 4. Como | `urdume-fase3-como` | stack, dados, integrações, deploy |
| 5. Visual | `urdume-fase4-visual` + `urdume-design-apply` | telas (Stitch) + logo (Nano Banana) em `docs/design/` |
| 6. Plano + implementação | `urdume-sdd-plan` → `urdume-sdd-implement` | features na ordem (core primeiro), prioridade questionada |
| 7. Teste guiado + publicação | `urdume-teste-guiado` → `urdume-publish` | veredito por passo + repo app no ar, sem chave |

A qualquer momento: `urdume-helphat` (agente professor explica o código criado) e
`urdume-secrets-guard` (varre chaves antes de qualquer commit/push).

## Regras que este scaffold NÃO quebra

- **work-ledger continua dono da fila**: tarefas do projeto também nascem no ledger.
- **SEM-RESTART-AUTO-26-11**: nada aqui reinicia serviço.
- **Mesclar, nunca substituir**: AGENTS.md.base é ponto de partida, não substitui o vigente.
- **Irreversível tem aval**: push pra internet/deploy de produto novo é card do Samuel.

## Fonte

Plano completo: `~/.hermes/plans/2026-12-06-urdume-vibe-code-sensato-plano.md`
Vídeo de origem: `https://youtu.be/51Ywx_rT9Tc` (transcrição em `~/.hermes/plans/` e tool-output da sessão).