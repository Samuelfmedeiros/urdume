# Métricas do piloto F4 — focinho-3d-zero (urdume)

## Resultado final

**11/11 critérios do brief medidos verdes** (`claim-check --repo <worktree>`: total 11, passou 11, falhou 0, veredito PASS).

| Métrica | Valor | Fonte |
|---|---|---|
| Tempo do 1º objetivo ao 100% | **~44 h** (15/12 23:24 → 17/12 20:26) | `roger-campaign-aberturas.jsonl` + `git log` (commit `df3bdfa`) |
| Rodadas de loop | **12** (3 campanhas × 4 rodadas) + fechamento manual | logs das 3 campanhas |
| Tokens LLM | **0** (`sessoes=0` nas rodadas medidas) | logs `tokens R1..R4` |
| Contraste do card | **PASS** (≥ 4,5:1) | claim `contraste-card-4-5` |
| Critérios medidos | **11/11 PASS** | `claim-check.py --claims focinho-3d-zero.claims.json --repo <worktree> --json` |

## Cronologia (prova real)

| Campanha | Início → fim | Resultado |
|---|---|---|
| 1ª (`1797387867`) | 15/12 23:24 → 16/12 00:46 | **MAXROUNDS 70** — só `focinho_spec.py` + testes (parser do spec), não o site |
| 2ª (`1797514800`) | 17/12 10:40 → 17/12 12:04 | **PLATEAU 35** — site 3D real, 5/11 claims |
| 3ª (`1797532350`) | 17/12 15:32 → 17/12 20:36 | **PLATEAU 35** — 5/11 claims |
| Fechamento manual | 17/12 20:26 (`df3bdfa`) | **11/11 PASS** — 6 gaps fechados manualmente |

## O que o F4 mediu (lições)

1. **Sem o gate I2 no orquestrador vivo**, a campanha mede só pytest/cobertura e não enxerga o brief (#4350). A rubrica do piloto foi criada como critic de projeto (`critic_check_focinho-3d-zero.py`, commit `2f333d93`) — agora mede os 11 claims.
2. **`command` sem `esperado_exit` passa vazio** — 5 claims saíram PASS num repo vazio. Corrigido no contrato (`0e2d325`: schema + `derivar_claims` carregam `esperado_exit`; depois `f9fd22d`: `{repo}` + arquivo `.claims.json`).
3. **O caminho do claim tem que ser `{repo}`**, não o path absoluto — a campanha roda em worktree.
4. **`count`/`occurrences` pedem `padrao`+`esperado`**, não `min`/`n` — o brief foi alinhado ao contrato real do claim-check.
5. **O PLATEAU é informação, não falha do método**: a nota = % de claims PASS − cobertura. Os 6 itens grandes (animais, seções, fallback, áudio, perf, minigame) ficaram de fora nas 3 campanhas e foram fechados manualmente — e agora medem 11/11.

## Comparação com o piloto anterior (focinho-3d existente, campanha `1796840084`)

| Métrica | Focinho existente | F4 (do zero) |
|---|---|---|
| Tempo objetivo→100 | ~1h30 | ~44 h (com 2 tentativas de loop que não convergiam) |
| Rodadas | 4 | 12 + fechamento manual |
| Tokens LLM | 0 | 0 |
| Nota | 100 | 100 (11/11 claims) |
| Intervenção manual pós-lançamento | 0 | necessária para os 6 gaps |

## Artefatos

- Site: `roger/focinho-3d-zero-20261217-153238` (commit `df3bdfa`, 59 arquivos).
- Critic de claims: `critic_check_focinho-3d-zero.py` (commit `2f333d93`).
- Claims: `~/.hermes/config/test-loop/focinho-3d-zero.claims.json` (11, `{repo}`).
- Relatórios: `~/.hermes/output/loop-focinho-3d-zero-20261216-0045.html`, `...-20261217-1204.html`.
- Ledger: **#4264 DONE**.
