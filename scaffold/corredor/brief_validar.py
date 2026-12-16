#!/usr/bin/env python3
"""Validador fail-closed do brief-roger (urdume, corredor para o Roger).

Regra do corredor: brief inválido NÃO gera config, NÃO abre approval, NÃO lança
campanha. Erros sempre em lista — o chamador decide o que fazer.

Correções do Muse (07/12/2026) incorporadas:
  1. critério de arte existe como tipo de PRIMEIRA CLASSE (`humano`) — não vira
     "suposição" que desaparece; vai para o atestado como veredito humano.
  2. (o gate de host adaptativo é o host_gate.py, não este arquivo.)

Uso:  python3 brief_validar.py <brief.json>    # rc 0 = válido, 2 = inválido
"""
from __future__ import annotations

import json
import re
import sys

TIPOS_CLAIM = {"exists", "present", "absent", "count", "occurrences", "command"}
PRIORIDADES = {"alta", "media", "baixa"}
VEREDITOS = {"funcionou", "nao-funcionou", "nao-deu-pra-testar", "pendente"}


def validar(brief: dict) -> tuple[list[str], dict]:
    """Devolve (lista de erros, info). Lista vazia = brief válido."""
    erros: list[str] = []

    if not isinstance(brief, dict):
        return ["brief não é um objeto JSON"], {}

    if brief.get("versao") != 1:
        erros.append("versao deve ser 1")

    objetivo = str(brief.get("objetivo") or "").strip()
    if len(objetivo) < 10:
        erros.append("objetivo: resultado esperado em uma frase observável (>= 10 caracteres)")

    alvo = brief.get("alvo") or {}
    for campo in ("projeto_config", "path", "dominio"):
        if not str(alvo.get(campo) or "").strip():
            erros.append(f"alvo.{campo}: obrigatório")
    slug = str(alvo.get("projeto_config") or "")
    if slug and not re.fullmatch(r"[a-z0-9-]+", slug):
        erros.append("alvo.projeto_config: só [a-z0-9-]")

    crits = brief.get("criterios_aceito")
    if not isinstance(crits, list) or not crits:
        erros.append("criterios_aceito: mínimo 1 critério")
        crits = []

    ids_vistos: set[str] = set()
    n_claim = 0
    n_humano = 0
    for i, c in enumerate(crits):
        if not isinstance(c, dict):
            erros.append(f"criterios_aceito[{i}]: não é objeto")
            continue
        cid = str(c.get("id") or "")
        if not re.fullmatch(r"[a-z0-9-]+", cid):
            erros.append(f"criterios_aceito[{i}].id: só [a-z0-9-]")
        elif cid in ids_vistos:
            erros.append(f"criterios_aceito[{i}].id: duplicado '{cid}'")
        ids_vistos.add(cid)

        if not str(c.get("passo") or "").strip():
            erros.append(f"criterios_aceito[{i}].passo: obrigatório")

        tipo = c.get("tipo")
        if tipo not in ("claim", "humano"):
            erros.append(f"criterios_aceito[{i}].tipo: 'claim' ou 'humano'")
        elif tipo == "claim":
            n_claim += 1
            claim = c.get("claim") or {}
            ct = claim.get("tipo")
            if ct not in TIPOS_CLAIM:
                erros.append(f"criterios_aceito[{i}].claim.tipo: um de {sorted(TIPOS_CLAIM)}")
            elif ct == "command":
                if not str(claim.get("comando") or "").strip():
                    erros.append(f"criterios_aceito[{i}].claim.comando: obrigatório no tipo command")
            elif not str(claim.get("alvo") or "").strip():
                erros.append(f"criterios_aceito[{i}].claim.alvo: obrigatório no tipo {ct}")
            # 16/12/2026: contrato REAL do claim-check (verifica()):
            # count/occurrences comparam com `esperado` (int); count sem
            # esperado passa com n>0 — exigir esperado aqui evita falso verde.
            if ct in ("count", "occurrences"):
                if not isinstance(claim.get("esperado"), int):
                    erros.append(
                        f"criterios_aceito[{i}].claim.esperado: inteiro obrigatório em {ct}")
            if ct in ("count", "occurrences", "present", "absent"):
                if not str(claim.get("padrao") or "").strip():
                    erros.append(
                        f"criterios_aceito[{i}].claim.padrao: obrigatório no tipo {ct}")
        else:
            n_humano += 1
            if not str(c.get("evidencia") or "").strip():
                erros.append(
                    f"criterios_aceito[{i}].evidencia: critério humano exige caminho de "
                    "evidência (screenshot/medição) — sem ela não há o que o dono julgar")

        ver = c.get("veredito", "pendente")
        if ver not in VEREDITOS:
            erros.append(f"criterios_aceito[{i}].veredito: um de {sorted(VEREDITOS)}")

    for i, o in enumerate(brief.get("objetivos") or []):
        if not isinstance(o, dict):
            erros.append(f"objetivos[{i}]: não é objeto")
            continue
        if not str(o.get("texto") or "").strip():
            erros.append(f"objetivos[{i}].texto: obrigatório")
        if o.get("prioridade") not in PRIORIDADES:
            erros.append(f"objetivos[{i}].prioridade: um de {sorted(PRIORIDADES)}")
        desafio = o.get("desafio") or {}
        if desafio.get("questionado") and desafio.get("resposta") not in (
                "mantida", "rebaixada", "promovida"):
            erros.append(
                f"objetivos[{i}].desafio: prioridade questionada exige resposta "
                "(mantida|rebaixada|promovida)")

    for i, hd in enumerate(brief.get("human_decisions") or []):
        if not isinstance(hd, dict):
            erros.append(f"human_decisions[{i}]: não é objeto")
            continue
        if not str(hd.get("id") or "").strip() or not str(hd.get("pergunta") or "").strip():
            erros.append(f"human_decisions[{i}]: id e pergunta obrigatórios")
        if hd.get("estado", "held") not in ("held", "decidida", "expirada"):
            erros.append(f"human_decisions[{i}].estado: held|decidida|expirada")

    return erros, {"n_claim": n_claim, "n_humano": n_humano}


def main() -> int:
    if len(sys.argv) != 2:
        print("uso: brief_validar.py <brief.json>", file=sys.stderr)
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8") as fh:
            brief = json.load(fh)
    except (OSError, ValueError) as e:
        print(f"BRIEF INVÁLIDO: não consegui ler JSON ({e})", file=sys.stderr)
        return 2
    erros, info = validar(brief)
    if erros:
        print(f"BRIEF INVÁLIDO ({len(erros)} problema(s)):")
        for e in erros:
            print(f"  - {e}")
        return 2
    print(f"BRIEF VÁLIDO: {info['n_claim']} claim / {info['n_humano']} humano "
          "(critérios humanos ficam pendentes no atestado, não somem)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())