#!/usr/bin/env python3
"""Deriva claims e mescla config test-loop de forma ADITIVA (nunca substitui).

Entrada: brief-roger.json válido. Saída: ~/.hermes/config/test-loop/<slug>.json

Regras (regra de mesclagem do Samuel):
  - se o config existe: .bak datado antes; campos existentes PRESERVADOS;
    só entram bloco `brief`, claims derivadas e `dominio`.
  - idempotente: rodar 2x não duplica claims (dedup por id).
  - claims derivadas SÓ dos critérios tipo=claim; critério tipo=humano NÃO
    gera claim — vira veredito humano no atestado (ponto 1 do Muse).

Tipos de claim suportados (medidos em claim-check.py):
    exists | present | absent | count | occurrences | command
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import datetime

CONFIG_DIR = os.path.expanduser("~/.hermes/config/test-loop")


def derivar_claims(brief: dict) -> list[dict]:
    """brief -> claims no formato do claim-check."""
    slug = brief["alvo"]["projeto_config"]
    claims: list[dict] = []
    for c in brief.get("criterios_aceito", []):
        if c.get("tipo") != "claim":
            continue
        cl = c.get("claim") or {}
        item = {
            "id": f"{slug}-{c['id']}",
            "tipo": cl["tipo"],
            "afirmacao": c["passo"],
        }
        if cl["tipo"] == "command":
            # claim-check espera o campo 'cmd' (medido no codigo, nao 'comando')
            item["cmd"] = cl["comando"]
            # 15/12/2026: sem esperado_exit/stdout_contem o claim-check da
            # PASS VAZIO em qualquer saida (medido no piloto F4: repo vazio
            # com 5 claims command "PASS"). Atravessam do brief.
            for k in ("esperado_exit", "stdout_contem", "stdout_nao_contem", "timeout"):
                if cl.get(k) is not None:
                    item[k] = cl[k]
        else:
            item["alvo"] = cl.get("alvo", "")
            if cl.get("padrao"):
                item["padrao"] = cl["padrao"]
            if cl.get("n") is not None:
                item["n"] = cl["n"]
        claims.append(item)
    return claims


def config_path(slug: str) -> str:
    return os.path.join(CONFIG_DIR, f"{slug}.json")


def mesclar(brief: dict, dry_run: bool = False) -> tuple[dict, list[str]]:
    """Devolve (config novo, mudanças). Idempotente na 2ª rodada."""
    slug = brief["alvo"]["projeto_config"]
    path = config_path(slug)
    mudancas: list[str] = []
    existente: dict = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            existente = json.load(fh)
        if not dry_run:
            bak = path.replace(".json", f".bak-{datetime.now():%Y%m%d-%H%M%S}")
            shutil.copy2(path, bak)
            os.chmod(bak, 0o600)
            mudancas.append(f"backup {os.path.basename(bak)}")

    cfg = dict(existente)  # preserva todo o existente
    bloco = {
        "objetivo": brief.get("objetivo"),
        "regras": brief.get("regras"),
        "escopo": brief.get("escopo"),
        "criterios_aceito": brief.get("criterios_aceito"),
        "human_decisions": brief.get("human_decisions", []),
        "ts": datetime.now().isoformat(timespec="seconds"),
        "origem": "urdume-corredor v1",
    }
    if cfg.get("brief") != bloco:
        cfg["brief"] = bloco
        mudancas.append("bloco brief gravado")
    if not cfg.get("dominio"):
        cfg["dominio"] = brief["alvo"].get("dominio", "roger")
        mudancas.append("dominio definido")

    claims_antigas = {c.get("id") for c in cfg.get("claims", []) if isinstance(c, dict)}
    novas = derivar_claims(brief)
    add = [c for c in novas if c["id"] not in claims_antigas]
    if add:
        cfg.setdefault("claims", []).extend(add)
        mudancas.append(f"{len(add)} claims derivadas")
    if "threshold" not in cfg:
        cfg["threshold"] = 100
        mudancas.append("threshold default 100")
    if not cfg.get("path"):
        cfg["path"] = brief["alvo"]["path"]
        mudancas.append("path do projeto definido")
    # REGRESSAO REAL 09/12: o worker do Roger (build_worker_prompt) exige
    # cfg['project']; sem ele a campanha MORRE com KeyError 'project' no meio
    # da rodada 1 (campanha focinho-3d-1796686251). Sempre preencher.
    if not cfg.get("project"):
        cfg["project"] = slug
        mudancas.append("project definido (exigido pelo worker do Roger)")
    # stack tambem e exigido (build_worker_prompt: cfg['stack'].get('unit'...))
    if not isinstance(cfg.get("stack"), dict):
        cfg["stack"] = {"unit": "", "e2e": "", "build": "",
                         "preview": "", "preview_port": None}
        mudancas.append("stack default definido (exigido pelo worker)")
    # demais campos exigidos pelo orquestrador (medidos via teste de integracao
    # que roda build_worker_prompt de verdade — cada KeyError virou default aqui)
    defaults = {
        "builder": None,
        "builder_model": "",
        "critic": None,
        "reviewers": None,
        "max_rounds": 4,
        "parallel": False,      # host instavel: paralelo 1
        "multimodal": False,
        "visual": {},
        "security": False,
        "rea": {"enabled": False, "auto": False},
        "claim_check_required": True,
        "workers": ["test", "lint"],   # nomes validos do orquestrador
    }
    for chave, valor in defaults.items():
        if chave not in cfg:
            cfg[chave] = valor
            mudancas.append(f"{chave} default")
    return cfg, mudancas


def gravar(brief: dict, dry_run: bool = False) -> dict:
    slug = brief["alvo"]["projeto_config"]
    cfg, mudancas = mesclar(brief, dry_run=dry_run)
    path = config_path(slug)
    if not dry_run:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    return {"slug": slug, "path": path, "mudancas": mudancas,
            "claims_total": len(cfg.get("claims", [])), "dry_run": dry_run,
            "config": cfg}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("uso: config_gerar.py <brief.json> [--dry-run]", file=sys.stderr)
        raise SystemExit(2)
    dry = "--dry-run" in sys.argv
    with open(sys.argv[1], encoding="utf-8") as fh:
        b = json.load(fh)
    r = gravar(b, dry_run=dry)
    r.pop("config", None)
    print(json.dumps(r, ensure_ascii=False, indent=2))