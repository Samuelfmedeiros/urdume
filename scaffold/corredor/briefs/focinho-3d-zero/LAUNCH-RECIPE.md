# Receita de lançamento do piloto F4 (focinho-3d-zero)

Autorização de custo do Samuel (15/12/2026): **"Grátis"** — builder em rota
gratuita, custo 0.

## Rota do builder (prova: roger-nopaid-guard.py --dry-run rc=0, 15/12 17:5x)
- `hermes-9router/rotacao-tokensave` — combo padrão do Roger, sem perna paga
  (roger-nopaid-guard: combos das configs validadas, nenhuma perna billable).
- ⚠️ NÃO usar `glm53-pin`: o guard registra que aquele combo NÃO EXISTE mais
  ("glm53-pin apontava para combo INEXISTENTE — builder rc=1 silencioso").
- Custo: `max_cost_brl: 0` na config (teto zero, falha fechado se cair em paga).

## Pré-condições (medir antes de lançar)
1. `python3 ~/.hermes/scripts/heavy-launch-guard.py` = CLEAR (mem >= 4096MB, PSI < 25)
2. Nenhum `loop_orchestrator_unified --project` vivo (slot global 1/1)
3. Intake executado (config em `~/.hermes/config/test-loop/focinho-3d-zero.json`)
   — a vigia `urdume-f4-vigia.py` (cron */20min) faz isso sozinho na janela.

## Comando (setsid, imune ao timeout do harness)
```bash
setsid nohup /home/samuel/.hermes/hermes-agent/venv/bin/python3 \
  /home/samuel/.hermes/scripts/loop_orchestrator_unified.py \
  --project focinho-3d-zero --threshold 100 \
  >> /tmp/opencode/orch-f4.log 2>&1 < /dev/null &
```

## Depois de entregar (tabela comparativa F4)
- tempo objetivo→nota 100, rodadas, tokens/sessões (log do piloto anterior: 1h30, 4 rodadas, 0 tokens)
- contraste do card >= 4.5:1 (critério `contraste-card-4-5`)
- registry no ledger (#4264) + `docs/metrics` do urdume.

## Custo
`max_cost_brl: 0` na config gerada pelo intake (ajustar após gerada) — builder
free não gera gasto, mas o teto 0 falha fechado se a rota cair em paga.
