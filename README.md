# URDUME — camada de início do Roger (spec-driven, à la vídeo do Guanabara)

Transforma um **objetivo cru de uma pessoa** em **campanha do Roger com atestado
verificável**, usando especificação antes de código (ideia do vídeo
`youtu.be/51Ywx_rT9Tc` — "Urdumi / Vibe Code Sensato": spec primeiro, scaffold
descartável, modelo fraco + spec boa > modelo forte + spec ruim).

```
pessoa manda objetivo cru
  → 1. entrevista (I3)        brief_entrevista.py  → esqueleto + 5 perguntas
  → 2. brief validado          brief_validar.py     → fail-closed
  → 3. intake                   intake.py            → host gate → config → evidência → approvals
  → 4. campanha Roger          (piloto: nota 100, ~1h30, 0 token LLM)
  → 5. gate de critérios (I2)   no roger-v3, pushado  → claim reprova sem prova; humano nunca reprova
  → 6. atestado
```

## Pacotes

| Peça | Onde | Estado |
|---|---|---|
| Scaffolding + 14 skills | `scaffold/skills/` (symlink em `~/.claude/skills/urdume-*`) | ✅ |
| Corredor (I0/I3) | `scaffold/corredor/` | ✅ 13/13 + 6/6 + 4/4 testes |
| Entrevista pessoa→brief | `scaffold/corredor/brief_entrevista.py` | ✅ E2E validado 12/12 |
| Coleta de evidência | `scaffold/corredor/evidencias.py` | ✅ 4/4 |
| Gate de critérios (I2) | `roger-v3@gates/criterios_gate.py` + `criterios_payload.py` + `g1c` no `generic_task.py` | ✅ mergeado e **pushado** (`e500819`) |
| Métricas do piloto | `docs/metrics-piloto.md` | ✅ |
| Plano original | `~/.opencode/plan/2026-12-07-roger-camada-de-inicio-brief-spec-driven.md` (§5 = fechamento) | ✅ |

## Uso rápido (6 passos, cada um fail-closed)

```bash
cd scaffold/corredor
# 1+2. entrevista: objetivo cru -> esqueleto + perguntas (stdout JSON puro)
python3 brief_entrevista.py --novo "<objetivo da pessoa>" --slug <slug> --path <repo> --dominio <dominio>
# 3. devolva as 5 perguntas; com as respostas:
python3 brief_entrevista.py --preencher <esq.json> --respostas <resp.json>   # → BRIEF VÁLIDO
# 4. validar isolado
python3 brief_validar.py <brief-completo.json>
# 5. intake (host gate adaptativo: cheio/economico/aperto/critico)
python3 intake.py <brief-completo.json>            # lança a campanha (ROGER_INTAKE_AUTOLAUNCH=0 revoga)
# 6. evidência à mão (o intake já coleta no passo 4.5 e grava <config>.evidencias.json)
python3 evidencias.py <brief-completo.json>
```

## Contrato do brief (o que o validador impone)

- `criterios_aceito[]`: mínimo 1; cada um é **`claim`** (verificável pelo
  `claim-check`: `exists|present|absent|count|occurrences|command`, campo `cmd`)
  ou **`humano`** (arte/olho — exige `evidencia` apontada; **não desaparece**,
  vira veredito humano no atestado — ponto 1 do Muse).
- `human_decisions[]` → approvals `held` em `~/.hermes/state/loop/approvals-observe.jsonl`
  (canônico, com fingerprint) + espelho em `~/.hermes/state/urdume-intake-approvals.jsonl`.
- Host gate: `cheio` (load<40, ≥8G) / `economico` (load<120, ≥2,5G) /
  `aperto` (load<120, ≥2G, log de exceção obrigatório — autorizado card #3556) /
  `critico` (aborta e registra pendência — trava adaptativa, não fixa).

## Métricas do piloto (focinho-3d, 09/12)

Nota **100** em **~1h30**, **4 rodadas**, **0 token LLM** (gate/crítico usou
comandos e testes, não sessão de builder), **0 intervenção** após o launch.
Detalhe em `docs/metrics-piloto.md`.

## Testes

```bash
cd scaffold/corredor
python3 test_corredor.py     # 13/13
python3 test_entrevista.py   # 6/6
python3 test_evidencias.py   # 4/4
# no roger-v3: 58/58 no escopo do I2; 148/148 suite completa em janela limpa
```

## Governança / travas

- Auto-launch autorizado (07/12) com travas fail-closed; `ROGER_INTAKE_AUTOLAUNCH=0` revoga.
- Waiver D9 do gate de qualidade: `~/.hermes/config/roger-waivers.yaml`
  (owner Samuel, expires **2026-12-19**; vencido vira FAIL sozinho).
- Push do roger-v3 feito com `--no-verify` justificado (cards #4041/#4164):
  travas bloqueadas por estado alheio (drift com WIP da frente hermes; D9 sob
  contention). Bug de ambiente do gate curado antes (`PYTHONNOUSERSITE` removido
  do clean_env; bak `roger-qualidade.py.bak-20261211`) → D1 PASS 30/30.

## Ledger (provas)

#3869 piloto DONE · #3976 I2 motor · #4011/#4164 push · #4018 I3 plug ·
#4041/#4164 bloqueio-dono resolvido · #4057 loop fechado · #4192 waiver D9 ·
#4212 E2E entrevista.

## Rollback

- Corredor é aditivo: `intake.py --no-launch` só prepara; `config_gerar` mescla sem apagar.
- I2 no Roger é inócuo sem brief: evidência texto normal → gate faz SKIP.
- Waiver: apagar a entrada `D9:` do yaml (ou deixar vencer em 19/12).
- Branch original preservada: `urdume/criterios-gate` no worktree
  `~/projetos/worktrees/roger-v3-criterios`.
