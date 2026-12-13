---
name: urdume-roger-intake
description: Use ao enviar um objetivo/trabalho para o Roger pela camada de início — monta o brief-roger.json (objetivo, prioridades, regras, critérios claim/humano), valida fail-closed, mescla o config test-loop, registra approvals held e lança a campanha (auto-launch autorizado pelo Samuel em 07/12/2026, com travas).
---

# URDUME roger-intake — camada de início do Roger

O Roger é a camada de FIM (gate → atestado). Esta skill é a camada de INÍCIO:
transforma um objetivo do Samuel/humano em **brief especificado** que alimenta o Roger.

## Fluxo de entrevista (I3 — entrada para OUTRA pessoa)

Quando o objetivo chega **cru** (pessoa no Telegram, Samuel ditando, delegação),
não escreva o brief à mão — conduza a entrevista:

```bash
# 1. esqueleto + as 5 perguntas da fase 1 (stdout JSON puro; avisos no stderr)
python3 scaffold/corredor/brief_entrevista.py --novo "<objetivo dito pela pessoa>" \
    --slug <slug> --path <repo> --dominio <dominio>
# 2. devolva as perguntas à pessoa (campo + pergunta do JSON)
# 3. com as respostas em JSON: preencha, VALIDE e (opcional) lance
python3 scaffold/corredor/brief_entrevista.py --preencher <esqueleto.json> <respostas.json> [--launch]
```

Regras da entrevista:
- 1 pergunta por vez (ou as 5 juntas se a pessoa pedir); `problema`/`resultado`
  vazios = brief inválido (fail-closed).
- O esqueleto nasce com 1 critério `humano` **sem evidência** de propósito: a
  pessoa PRECISA apontar a prova (screenshot/medição) antes de validar.
- Nunca inventar resposta pela pessoa; `prazo` em branco = "sem prazo obrigatório".

## Fluxo (6 passos, cada um fail-closed)

1. **Planejar** — `urdume-planejador.html` (4 fases) ou direto no JSON. O brief
   segue `scaffold/corredor/brief.schema.json`.
2. **Validar** — `python3 scaffold/corredor/brief_validar.py <brief.json>` (rc 0).
3. **Medir host** — `python3 scaffold/corredor/host_gate.py --json`
   - `cheio` (load<40 e ≥8G): paralelismo 2
   - `economico` (load<120 e ≥2,5G): paralelismo 1, modelo leve
   - `aperto` (load<120 e ≥2G): paralelismo 1, modelo leve + **log de exceção
     obrigatório** (`~/.hermes/state/urdume-intake-excecoes.jsonl`) — autorizado
     pelo Samuel em 07/12 (card #3556, saída 3)
   - `critico` (qualquer outro): ABORTA e registra pendência (correção do Muse:
     trava adaptativa, senão o intake nunca lançaria neste host)
4. **Gerar config** — `python3 scaffold/corredor/config_gerar.py <brief.json>`
   (aditivo: preserva o config existente, deriva claims dos critérios `claim`,
   idempotente).
5. **Coletar evidência** — `python3 scaffold/corredor/evidencias.py <brief.json>`
   roda o claim-check real e devolve `{ca-id: PASS|FAIL}`. O `intake.py` já faz
   isso no passo 4.5 e grava o payload `{"_config":..,"_evidencias":..}` em
   `<config>.evidencias.json` — é esse payload que o `criterios_brief_gate` do
   Roger (I2, mergeado) usa no gate. Critério `humano` nunca é coletado aqui.
6. **Rodar intake** — `python3 scaffold/corredor/intake.py <brief.json>`
   - lança a campanha via `roger_campaign_launch.py <slug> [threshold]`;
   - `--no-launch` só prepara; `ROGER_INTAKE_AUTOLAUNCH=0` revoga o auto-launch;
   - approvals (`human_decisions`) são gravados em **DOIS** lugares:
     - **canônico** `~/.hermes/state/loop/approvals-observe.jsonl` (formato do
       `roger-approvals-review`, com `fingerprint`) — é aqui que você decide;
     - espelho do corredor `~/.hermes/state/urdume-intake-approvals.jsonl`
       (rastreio, idempotente por fingerprint).

## O brief (regras que o validador impõe)

- `objetivo`: resultado observável em uma frase (≥ 10 caracteres).
- `criterios_aceito`: mínimo 1; cada um é **`claim`** (verificável pelo claim-check:
  `exists|present|absent|count|occurrences|command`, campo `cmd` para command) ou
  **`humano`** (arte/olho — exige `evidencia` apontada; **não desaparece**, vira
  veredito humano no atestado — ponto 1 do Muse).
- `objetivos[].prioridade` em `alta|media|baixa`; se `desafio.questionado`, a
  resposta é obrigatória (`mantida|rebaixada|promovida`).
- `human_decisions[]` (aprovações do dono) entram como `held` — integram o
  `roger-approvals-review` (decisão 4 do Samuel, 07/12).

## Exemplo mínimo

```json
{
  "versao": 1,
  "objetivo": "Corrigir o contraste do header do site X para 4.5:1",
  "criterios_aceito": [
    {"id": "teste-verde", "tipo": "claim", "passo": "suite passa",
     "claim": {"tipo": "command", "comando": "cd <repo> && npm test"}},
    {"id": "visual-ok", "tipo": "humano", "passo": "header ficou legível?",
     "evidencia": "<repo>/_shots/header.png", "veredito": "pendente"}
  ],
  "alvo": {"projeto_config": "site-x", "path": "<repo>", "dominio": "roger"}
}
```

## Travas do auto-launch (autorizadas por Samuel, fail-closed)

Brief válido E host não-crítico E claims sem falso-positivo E config existente.
Crítico → aborta (rc 3) e registra em `~/.hermes/state/urdume-intake-pendentes.jsonl`
com a medição (load/MB) — é card, não silêncio.

## Testes

```bash
python3 -m pytest scaffold/corredor/test_corredor.py scaffold/corredor/test_entrevista.py scaffold/corredor/test_evidencias.py -q   # 23 casos: validador, merge, tiers, E2E, approvals canônico, entrevista, evidências
```

## Decidir um approval (como o Samuel)

```bash
python3 ~/.hermes/scripts/roger-approvals-review.py --tail      # ver pendentes + fingerprint
python3 ~/.hermes/scripts/roger-approvals-review.py --decide <fingerprint> approve|reject
```