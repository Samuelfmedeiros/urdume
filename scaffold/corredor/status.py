#!/usr/bin/env python3
"""Status do corredor urdume -> Roger (humano e máquina).

Mostra, sem lançar nada:
  - tier atual do host (por que o intake lançaria ou abortaria AGORA)
  - pendências de launch registradas (aguardando janela)
  - approvals held (o que espera decisão do Samuel)
  - configs de test-loop gerados a partir de briefs

Uso:  python3 status.py [--json]
"""
from __future__ import annotations

import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import host_gate  # noqa: E402

PENDENCIAS = os.path.expanduser(
    "~/.hermes/state/urdume-intake-pendentes.jsonl")
APPROVALS = os.path.expanduser(
    "~/.hermes/state/urdume-intake-approvals.jsonl")
CONFIG_LOOP = os.path.expanduser("~/.hermes/config/test-loop")


def _ler_jsonl(path: str) -> list:
    if not os.path.exists(path):
        return []
    regs = []
    with open(path, encoding="utf-8") as fh:
        for linha in fh:
            try:
                reg = json.loads(linha)
                if isinstance(reg, dict):
                    regs.append(reg)
            except ValueError:
                continue
    return regs


def coletar() -> dict:
    ok, tier = host_gate.pode_lancar()
    load1, avail = host_gate.medir()
    tier = dict(tier)
    tier["load1"] = load1
    tier["avail_mb"] = avail
    pends = _ler_jsonl(PENDENCIAS)
    aps = _ler_jsonl(APPROVALS)
    held = [a for a in aps if str(a.get("estado", "held")) == "held"]
    configs = []
    for path in sorted(glob.glob(os.path.join(CONFIG_LOOP, "*.json"))):
        try:
            with open(path, encoding="utf-8") as fh:
                cfg = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(cfg.get("brief"), dict):
            configs.append({
                "slug": os.path.basename(path)[:-5],
                "objetivo": (cfg["brief"].get("objetivo") or "")[:80],
                "claims": len(cfg.get("claims", [])),
            })
    return {
        "host": {"tier": tier["tier"], "load1": tier["load1"],
                 "avail_mb": tier["avail_mb"], "lanca": ok,
                 "motivo": tier["motivo"]},
        "pendencias": [{"slug": p.get("slug"), "estado": p.get("estado"),
                        "motivo": (p.get("motivo") or "")[:90]}
                       for p in pends],
        "approvals_held": [{"slug": a.get("slug"), "id": a.get("id"),
                            "pergunta": (a.get("pergunta") or "")[:70],
                            "fingerprint": a.get("fingerprint")}
                           for a in held],
        "configs_brief": configs,
    }


def main(argv: list[str]) -> int:
    d = coletar()
    if "--json" in argv:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return 0
    h = d["host"]
    print(f"HOST: tier={h['tier']} load={h['load1']} avail={h['avail_mb']}MB "
          f"-> {'PODE lançar' if h['lanca'] else 'ABORTA'}")
    print(f"  {h['motivo']}")
    print(f"\nPENDÊNCIAS DE LAUNCH: {len(d['pendencias'])}")
    for p in d["pendencias"]:
        print(f"  - [{p['estado']}] {p['slug']}: {p['motivo']}")
    print(f"\nAPPROVALS HELD (decisão do Samuel): {len(d['approvals_held'])}")
    for a in d["approvals_held"]:
        print(f"  - {a['slug']}/{a['id']} fp={a.get('fingerprint')}: {a['pergunta']}")
    print(f"\nCONFIGS DE BRIEF: {len(d['configs_brief'])}")
    for c in d["configs_brief"]:
        print(f"  - {c['slug']}: {c['claims']} claims — {c['objetivo']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))