#!/usr/bin/env python3
"""Coleta evidência dos critérios `claim` do brief (fecha o loop → gate do I2).

Uso: python3 evidencias.py <brief.json> [--out evidencias.json]

Para cada critério tipo=claim, roda o claim-check do Hermes (fonte da verdade
dos tipos exists/present/absent/count/occurrences/command) e devolve o mapa
{ca-id: PASS|FAIL} no contrato do criterios_brief_gate / payload do I2.

Critério tipo=humano NÃO é coletado aqui: exige olho do dono (ponto 1 do Muse).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config_gerar import derivar_claims  # noqa: E402
from brief_validar import validar  # noqa: E402

CLAIM_CHECK = os.path.expanduser("~/.hermes/scripts/claim-check.py")


def coletar(brief: dict, claim_check: str = CLAIM_CHECK) -> dict:
    """Roda os claims do brief e devolve {ca-id: PASS|FAIL}."""
    slug = brief["alvo"]["projeto_config"]
    claims = derivar_claims(brief)
    if not claims:
        return {}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                     prefix=f"claims-{slug}-",
                                     dir=AQUI) as tmp:
        json.dump({"path": brief["alvo"]["path"], "claims": claims}, tmp)
        caminho = tmp.name
    try:
        # 16/12/2026: claims derivados usam `{repo}` (campanha roda em
        # worktree). Sem --repo o claim-check reprova placeholder (fail-closed).
        _cmd = [sys.executable, claim_check, "--claims", caminho, "--json"]
        _repo = str((brief.get("alvo") or {}).get("path") or "").strip()
        if _repo:
            _cmd += ["--repo", _repo]
        r = subprocess.run(_cmd, capture_output=True, text=True, timeout=1800)
        try:
            saida = json.loads(r.stdout)
        except ValueError:
            raise RuntimeError(f"claim-check não devolveu JSON: "
                               f"{(r.stderr or '')[-200:]}")
    finally:
        os.unlink(caminho)

    # formato do claim-check --json: {"claims": [{id, status, ...}], ...}
    resultados = saida.get("claims", []) if isinstance(saida, dict) else saida
    ev: dict = {}
    prefixo = f"{slug}-"
    for item in resultados:
        if not isinstance(item, dict):
            continue
        cid = str(item.get("id", ""))
        if cid.startswith(prefixo):
            ev[cid[len(prefixo):]] = str(item.get("status", "")).upper() or "FAIL"
    return ev


def main(argv: list[str]) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("brief")
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    with open(a.brief, encoding="utf-8") as fh:
        brief = json.load(fh)
    erros, info = validar(brief)
    if erros:
        print("BRIEF INVÁLIDO — corrija antes de coletar:")
        for e in erros:
            print(f"  - {e}")
        return 2
    try:
        ev = coletar(brief)
    except (RuntimeError, OSError) as e:
        print(f"COLETA FALHOU: {e}", file=sys.stderr)
        return 1
    payload = json.dumps(ev, ensure_ascii=False)
    print(f"evidencias: {payload}")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(ev, fh, ensure_ascii=False, indent=1)
        print(f"gravado: {a.out}")
    n_fail = sum(1 for v in ev.values() if v != "PASS")
    print(f"resumo: {len(ev)} claim(s), {n_fail} reprovado(s)")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))