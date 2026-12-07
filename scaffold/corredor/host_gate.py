#!/usr/bin/env python3
"""Gate de host ADAPTATIVO do corredor urdume → Roger.

Correção do ponto 2 do Muse (07/12/2026): a trava fixa "load<40 e 8 GB livres"
fazia o intake quase nunca lançar — o gargalo continuava sendo a RAM. A política
de autonomia do ecossistema já diz o certo: carga alta REDUZ paralelismo, só
RAM crítica impede. Este gate materializa os três tiers:

  cheio     load1 < 40   e avail >= 8G    -> paralelismo 2 (padrão)
  economico load1 < 120  e avail >= 2.5G  -> paralelismo 1, modelo leve
  aperto    load1 < 120  e avail >= 2.0G  -> paralelismo 1, modelo leve,
                                              COM log de exceção (autorizado
                                              pelo Samuel 07/12, card #3556)
   critico   qualquer outro estado          -> ABORTA (fail-closed) + card

Medição sempre na hora (nada de cache): /proc/loadavg + /proc/meminfo.

Uso:  python3 host_gate.py            # humano: mede e diz o tier
      python3 host_gate.py --json     # máquina: {"tier": ..., "motivo": ...}
"""
from __future__ import annotations

import json
import sys

LIMITE_LOAD_CHEIO = 40.0
LIMITE_LOAD_ECONOMICO = 120.0
LIMITE_RAM_CHEIO_MB = 8192
LIMITE_RAM_ECONOMICO_MB = 2560
LIMITE_RAM_APERTO_MB = 2048


def medir() -> tuple[float, int]:
    """(load1, MemAvailable em MB). Falha de leitura = load gigante (aborta)."""
    try:
        load1 = float(open("/proc/loadavg").read().split()[0])
    except (OSError, ValueError, IndexError):
        load1 = 999.0
    try:
        avail_mb = 0
        for linha in open("/proc/meminfo"):
            if linha.startswith("MemAvailable:"):
                avail_mb = int(linha.split()[1]) // 1024
                break
    except OSError:
        avail_mb = 0
    return load1, avail_mb


def classificar(load1: float, avail_mb: int) -> dict:
    if load1 < LIMITE_LOAD_CHEIO and avail_mb >= LIMITE_RAM_CHEIO_MB:
        return {"tier": "cheio", "paralelismo": 2, "modelo": "padrao",
                "motivo": f"load {load1:.1f} < {LIMITE_LOAD_CHEIO}, "
                          f"{avail_mb} MB >= {LIMITE_RAM_CHEIO_MB} MB"}
    if load1 < LIMITE_LOAD_ECONOMICO and avail_mb >= LIMITE_RAM_ECONOMICO_MB:
        return {"tier": "economico", "paralelismo": 1, "modelo": "leve",
                "motivo": f"load {load1:.1f} < {LIMITE_LOAD_ECONOMICO}, "
                          f"{avail_mb} MB >= {LIMITE_RAM_ECONOMICO_MB} MB "
                          "(modo econômico: paralelismo 1, modelo leve)"}
    if load1 < LIMITE_LOAD_ECONOMICO and avail_mb >= LIMITE_RAM_APERTO_MB:
        return {"tier": "aperto", "paralelismo": 1, "modelo": "leve",
                "excecao": True,
                "motivo": (f"load {load1:.1f} < {LIMITE_LOAD_ECONOMICO}, "
                           f"{avail_mb} MB >= {LIMITE_RAM_APERTO_MB} MB "
                           "(APERTO autorizado pelo Samuel 07/12: paralelismo 1, "
                           "modelo leve, log de exceção obrigatório)")}
    return {"tier": "critico", "paralelismo": 0, "modelo": "nenhum",
            "motivo": f"load {load1:.1f}, {avail_mb} MB disponíveis — "
                      f"mínimo para econômico é {LIMITE_RAM_ECONOMICO_MB} MB; "
                      "host não sustenta campanha agora"}


def pode_lancar(load1: float | None = None, avail_mb: int | None = None) -> tuple[bool, dict]:
    if load1 is None or avail_mb is None:
        load1, avail_mb = medir()
    r = classificar(load1, avail_mb)
    return r["tier"] != "critico", r


def main(argv: list[str]) -> int:
    load1, avail = medir()
    ok, r = pode_lancar(load1, avail)
    r["load1"] = round(load1, 2)
    r["mem_available_mb"] = avail
    r["lanca"] = ok
    if "--json" in argv:
        print(json.dumps(r, ensure_ascii=False))
    else:
        print(f"tier: {r['tier']}  (load {load1:.1f}, {avail} MB livres)")
        print(f"motivo: {r['motivo']}")
        print("veredito: " + ("PODE lançar" if ok else "ABORTA — fail-closed"))
    return 0 if ok else 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))