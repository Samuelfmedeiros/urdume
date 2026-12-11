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
EXCECOES = os.path.expanduser("~/.hermes/state/urdume-intake-excecoes.jsonl")
# store canonico do roger-approvals-review (formato medido no escritor do
# loop_orchestrator_unified: fingerprint sha1[:12] + human_decision)
APPROVALS_CANONICO = os.path.join(
    os.environ.get("HERMES", os.path.expanduser("~/.hermes")),
    "state", "loop", "approvals-observe.jsonl")


def _fingerprint(*partes) -> str:
    import hashlib
    return hashlib.sha1(json.dumps(list(partes), sort_keys=True,
                                   default=str, ensure_ascii=False)
                        .encode("utf-8")).hexdigest()[:12]


def _fingerprints_existentes(path: str) -> set:
    fps: set = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for linha in fh:
                try:
                    reg = json.loads(linha)
                    if isinstance(reg, dict) and reg.get("fingerprint"):
                        fps.add(reg["fingerprint"])
                except ValueError:
                    continue
    return fps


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
    """Grava as human_decisions do brief nos DOIS stores:
    - o canônico do roger-approvals-review (com fingerprint — o --decide
      funciona direto nele), idempotente por fingerprint;
    - o espelho do corredor (rastreio próprio).
    """
    ids: list[str] = []
    slug = brief["alvo"]["projeto_config"]
    fps_canonicas = _fingerprints_existentes(APPROVALS_CANONICO)
    for hd in brief.get("human_decisions", []):
        fp = _fingerprint(slug, hd["id"], hd["pergunta"])
        if fp not in fps_canonicas:
            _anexar(APPROVALS_CANONICO, {
                "ts": _agora(),
                "project": slug,
                "modo": "observe",
                "decisao": hd["pergunta"],
                "seats": [],
                "motivos": ["urdume-brief:" + hd["id"]],
                "fingerprint": fp,
                "human_decision": None,
                "acoes": {"aprovou": False, "push": False,
                          "merge": False, "deploy": False},
            })
            fps_canonicas.add(fp)
        _anexar(APPROVALS, {
            "ts": _agora(),
            "slug": slug,
            "id": hd["id"],
            "pergunta": hd["pergunta"],
            "opcoes": hd.get("opcoes", []),
            "estado": hd.get("estado", "held"),
            "fingerprint": fp,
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

    # 4.5 coleta de evidência dos claims (alimenta o criterios_brief_gate do I2):
    # grava o payload {"_config":..,"_evidencias":..} ao lado do config. Se falhar,
    # NÃO bloqueia o launch — o gate faz SKIP sem payload (fail-closed no Roger).
    try:
        import evidencias as _ev
        ev = _ev.coletar(brief) if not dry else {}
        ev_path = r["path"] + ".evidencias.json"
        if not dry:
            with open(ev_path, "w", encoding="utf-8") as fh:
                json.dump({"_config": r.get("config", {}), "_evidencias": ev},
                          fh, ensure_ascii=False, indent=2)
            os.chmod(ev_path, 0o600)
        resumo["evidencias"] = {"path": ev_path, "n": len(ev),
                                "fail": [k for k, v in ev.items() if v != "PASS"]}
        resumo["etapas"].append("evidencias coletadas")
    except (RuntimeError, OSError, ValueError) as e:
        resumo["evidencias"] = {"erro": str(e)}
        resumo["etapas"].append("evidencias INCONCLUSIVAS (gate fara SKIP)")

    # 4. approvals held
    held = registrar_approvals(brief)
    if held:
        resumo["approvals_held"] = held
        resumo["etapas"].append("approvals held")

    # 5. launch
    autolaunch = os.environ.get("ROGER_INTAKE_AUTOLAUNCH", "1") != "0"
    # tier aperto: exceção autorizada pelo Samuel (card #3556) — log OBRIGATÓRIO
    # antes de lançar, para a ficha da campanha mostrar por que lançou no aperto.
    if tier.get("tier") == "aperto" and not (dry or no_launch) and autolaunch:
        _anexar(EXCECOES, {
            "ts": _agora(),
            "slug": slug,
            "brief_arquivo": brief.get("_arquivo", ""),
            "motivo": tier.get("motivo", ""),
            "medicao": {"load1": host_gate.medir()[0],
                        "avail_mb": host_gate.medir()[1]},
            "autorizacao": "Samuel 07/12/2026 — card #3556, saída 3: tier aperto "
                           "(2,0–2,5 GB) com paralelismo 1",
        })
        resumo["excecao_host"] = EXCECOES
        resumo["etapas"].append("exceção aperto registrada")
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