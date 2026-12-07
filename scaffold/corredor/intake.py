#!/usr/bin/env python3
"""URDUME intake — o corredor: camada de início (brief) -> camada de fim (Roger).

Fluxo fail-closed (cada etapa pode abortar):
  1. validar brief                (brief_validar.validar)      -> rc 2
  2. medir host                   (host_gate.pode_lancar)      -> rc 3 + card pendente
  3. gerar/mesclar config         (config_gerar.gravar)
  4. registrar approvals held     (human_decisions do brief — decisão 4 do Samuel)
  5. lançar campanha              (roger_campaign_launch.py <slug> [threshold])
       - só se tier != crítico
       - só se ROGER_INTAKE_AUTOLAUNCH != "0" (flag de revogação do dono)
       - --no-launch / --dry-run para preparar sem lançar

Uso:
  python3 intake.py <brief.json>                  # fluxo completo
  python3 intake.py <brief.json> --no-launch      # prepara tudo, NÃO lança
  python3 intake.py <brief.json> --dry-run        # só valida + mede host, não escreve
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config_gerar  # noqa: E402
import host_gate  # noqa: E402
from brief_validar import validar  # noqa: E402

LAUNCHER = os.path.expanduser("~/.hermes/scripts/roger_campaign_launch.py")
PENDENCIAS = os.path.expanduser("~/.hermes/state/urdume-intake-pendentes.jsonl")
APPROVALS = os.path.expanduser("~/.hermes/state/urdume-intake-approvals.jsonl")


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _anexar(path: str, obj: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False) + "\n")


def registrar_pendente(brief: dict, motivo: str, tier: dict) -> None:
    _anexar(PENDENCIAS, {
        "ts": _agora(),
        "slug": brief["alvo"]["projeto_config"],
        "brief_arquivo": brief.get("_arquivo", ""),
        "objetivo": brief.get("objetivo"),
        "motivo": motivo,
        "tier": tier,
        "estado": "aguardando-janela",
    })


def registrar_approvals(brief: dict) -> list[str]:
    ids: list[str] = []
    for hd in brief.get("human_decisions", []):
        _anexar(APPROVALS, {
            "ts": _agora(),
            "slug": brief["alvo"]["projeto_config"],
            "id": hd["id"],
            "pergunta": hd["pergunta"],
            "opcoes": hd.get("opcoes", []),
            "estado": hd.get("estado", "held"),
        })
        ids.append(hd["id"])
    return ids


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("uso: intake.py <brief.json> [--no-launch] [--dry-run]",
              file=sys.stderr)
        return 2
    brief_path = os.path.abspath(argv[1])
    no_launch = "--no-launch" in argv
    dry = "--dry-run" in argv

    # 1. valida (fail-closed)
    try:
        with open(brief_path, encoding="utf-8") as fh:
            brief = json.load(fh)
    except (OSError, ValueError) as e:
        print(f"INTAKE ABORTADO: brief ilegível ({e})", file=sys.stderr)
        return 2
    brief["_arquivo"] = brief_path
    erros, info = validar(brief)
    resumo_erros = {"n_claim": info.get("n_claim", 0), "n_humano": info.get("n_humano", 0)}
    if erros:
        print("INTAKE ABORTADO — brief inválido:")
        for e in erros:
            print(f"  - {e}")
        return 2
    slug = brief["alvo"]["projeto_config"]
    resumo: dict = {"slug": slug, "etapas": []}

    # 2. host gate
    ok, tier = host_gate.pode_lancar()
    resumo["tier"] = tier
    if not ok:
        registrar_pendente(brief, tier["motivo"], tier)
        print(f"INTAKE ABORTADO (host crítico): {tier['motivo']}")
        print(f"  pendência registrada em {PENDENCIAS} — retomar na janela")
        return 3
    resumo["etapas"].append("host ok")

    # 3. config (aditivo)
    r = config_gerar.gravar(brief, dry_run=dry)
    resumo["config"] = {k: v for k, v in r.items() if k != "config"}
    resumo["etapas"].append("config gerado")

    # 4. approvals held
    held = registrar_approvals(brief)
    if held:
        resumo["approvals_held"] = held
        resumo["etapas"].append("approvals held")

    # 5. launch
    autolaunch = os.environ.get("ROGER_INTAKE_AUTOLAUNCH", "1") != "0"
    if dry:
        resumo["launch"] = "dry-run (nada escrito)"
    elif no_launch or not autolaunch:
        resumo["launch"] = "preparado, NÃO lançado (--no-launch ou ROGER_INTAKE_AUTOLAUNCH=0)"
    else:
        try:
            p = subprocess.run(
                [sys.executable, LAUNCHER, slug, str(brief.get("threshold", 100))],
                capture_output=True, text=True, timeout=180)
            resumo["launch"] = {"rc": p.returncode,
                                "stdout": (p.stdout or "")[-2000:],
                                "stderr": (p.stderr or "")[-1000:]}
        except (OSError, subprocess.TimeoutExpired) as e:
            resumo["launch"] = {"erro": str(e)}
            print(json.dumps(resumo, ensure_ascii=False, indent=2))
            return 4

    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))