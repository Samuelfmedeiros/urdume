# Métricas do piloto — camada de início do Roger (urdume-corredor)

**Campanha:** `roger-campaign-focinho-3d-1796840084` · **RESULT: DONE (nota 100, rodada 4)**
**Data:** 09/12/2026 · **Brief:** `scaffold/corredor/briefs/focinho-3d-20261207.json`

## Números

| Métrica | Valor | Fonte |
|---|---|---|
| Tempo objetivo → nota 100 | **~1h30** (lançada ~15:30, DONE 17:01) | log da campanha |
| Rodadas até 100 | **4** | log (`RODADA 4: NOTA 100`) |
| Tokens LLM gastos | **0** (`sessoes=0` nas 4 rodadas) | log (`tokens R1..R4`) |
| Intervenção manual após o launch | **0** (campanha se autoconcertou) | log |
| Gaps reais encontrados | **2** (R1: ambiente/critic; R3: pytest 12 falhas) | log |

## Leitura

- **Spec primeiro pagou:** o brief já dizia o que era critério (2 claims dos gates
  reais + 2 humanos). A campanha não gastou rodada decidindo o que fazer.
- **A campanha fez o papel de cliente-agente:** achou o gap de pytest sozinho na
  rodada 3, e ele foi curado antes da rodada 4 — loop completo sem supervisão.
- **Custo zero de LLM:** o gate/crítico usou comandos e testes, não sessão de
  builder. A arquitetura (especificação + medição determinística) dispensa
  modelo caro para o ciclo inteiro — exatamente a tese do vídeo do Urdumi.
- **Última milha foi humana:** a correção do lint/ambiente (rodada 3 → 4) foi
  feita por este agente no turno seguinte — o loop fecha, mas a cura de gap
  de ambiente continua sendo trabalho do operador.

## Para o caso de uso (skills-shop / card do Samuel)

- Um objetivo cru de pessoa → brief → campanha → **nota 100 em ~1h30, 0 token**.
- Buraco atual: a entrevista (I3) e a coleta de evidência dos critérios `claim`
  são passos do operador; automatizar a coleta é o próximo salto.