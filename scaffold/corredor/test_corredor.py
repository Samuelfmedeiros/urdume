#!/usr/bin/env python3
"""Suíte de testes do corredor urdume -> Roger (pytest, sem navegador).

Roda: python3 -m pytest test_corredor.py   (ou direto: python3 test_corredor.py)
13 casos:

  1.  validador aceita o brief piloto (2 claim + 2 humano)
  2.  validador reprova brief quebrado (fail-closed): objetivo curto, criterio
      claim sem claim.tipo, criterio humano sem evidencia, prioridade sem desafio
  3-6. config_gerar aditivo + idempotente (preserva existente, deriva claims
      com campo cmd, preenche path/project ausentes — regressões do launcher)
  7.  host_gate classifica os tiers (cheio/economico/aperto/critico)
  8-9. intake end-to-end: host 'economico', launcher stubado -> fluxo completo
      (config + approvals held + launch chamado)
  10. intake end-to-end: host 'critico' -> aborta rc 3 e registra pendencia
  11. approvals no store canonico (formato + fingerprint + idempotente)
  12. tier 'aperto' lanca, mas o log de excecao e obrigatorio (card #3556)
  13. integracao real: config gerado sobrevive ao build_worker_prompt do Roger
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import config_gerar  # noqa: E402
import host_gate  # noqa: E402
import intake  # noqa: E402
from brief_validar import validar  # noqa: E402

BRIEF_PILOTO = os.path.join(AQUI, "briefs", "focinho-3d-20261207.json")


def carregar_piloto() -> dict:
    with open(BRIEF_PILOTO, encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture
def intake_patch(tmp_path, monkeypatch):
    """Isola intake/config em tmp_path e força host 'economico' (patch integral)."""
    monkeypatch.setattr(
        intake.host_gate, "pode_lancar",
        lambda: (True, {"tier": "economico", "paralelismo": 1,
                        "motivo": "teste"}))
    cfg_dir = str(tmp_path / "test-loop")
    os.makedirs(cfg_dir, exist_ok=True)
    monkeypatch.setattr(intake.config_gerar, "CONFIG_DIR", cfg_dir)
    monkeypatch.setattr(intake, "PENDENCIAS", str(tmp_path / "pend.jsonl"))
    monkeypatch.setattr(intake, "APPROVALS", str(tmp_path / "appr.jsonl"))
    monkeypatch.setattr(intake, "APPROVALS_CANONICO",
                        str(tmp_path / "approvals-observe.jsonl"))
    monkeypatch.setattr(intake, "EXCECOES", str(tmp_path / "excecoes.jsonl"))
    monkeypatch.setenv("ROGER_INTAKE_AUTOLAUNCH", "1")
    return tmp_path


def _rodar_intake_com_stub(monkeypatch) -> tuple[int, dict]:
    """Roda intake.main com subprocess.run stubado (launch nao executa de verdade)."""
    chamado: dict = {}

    def stub_run(args, **kw):
        chamado["args"] = args
        return subprocess.CompletedProcess(args, 0, "campanha lancada", "")

    monkeypatch.setattr(subprocess, "run", stub_run)
    monkeypatch.setattr(intake, "LAUNCHER", "/bin/true")
    rc = intake.main(["intake.py", BRIEF_PILOTO])
    return rc, chamado


# ---------- 1. validador: piloto ----------
def test_validador_aceita_piloto() -> None:
    erros, info = validar(carregar_piloto())
    assert not erros, erros
    assert info["n_claim"] == 2 and info["n_humano"] == 2


# ---------- 2. validador: fail-closed ----------
def test_validador_reprova_quebrado() -> None:
    b = carregar_piloto()
    b["objetivo"] = "curto"
    b["criterios_aceito"].append({"id": "x1", "tipo": "claim", "passo": "sem claim",
                                  "claim": {}})
    b["criterios_aceito"].append({"id": "x2", "tipo": "humano", "passo": "sem evidencia"})
    b["objetivos"][0]["desafio"] = {"questionado": True}
    erros, _ = validar(b)
    assert any("objetivo" in e for e in erros), erros
    assert any("evidencia" in e for e in erros), erros
    assert any("desafio" in e for e in erros), erros


# ---------- 3-6. config: aditivo + idempotente ----------
def _setup_config_merge(tmp_path, monkeypatch) -> dict:
    """Setup comum dos casos 3-6: config existente alheio + gravar 2 rodadas."""
    cfg_dir = str(tmp_path / "test-loop")
    os.makedirs(cfg_dir)
    monkeypatch.setattr(config_gerar, "CONFIG_DIR", cfg_dir)
    existente = {"path": "/tmp/nao-mexer", "claims": [
        {"id": "meu-claim-antigo", "tipo": "exists", "alvo": "/tmp/x"}],
        "threshold": 90}
    with open(os.path.join(cfg_dir, "focinho-3d.json"), "w",
              encoding="utf-8") as fh:
        json.dump(existente, fh)

    r1 = config_gerar.gravar(carregar_piloto())
    with open(r1["path"], encoding="utf-8") as fh:
        cfg1 = json.load(fh)

    r2 = config_gerar.gravar(carregar_piloto())  # 2a rodada
    with open(r2["path"], encoding="utf-8") as fh:
        cfg2 = json.load(fh)

    # regressao do launch: config sem 'path'/'project' (launcher/worker exigem)
    with open(os.path.join(cfg_dir, "sem-path.json"), "w",
              encoding="utf-8") as fh:
        json.dump({"claims": []}, fh)
    b2 = carregar_piloto()
    b2["alvo"] = dict(b2["alvo"], projeto_config="sem-path")
    config_gerar.gravar(b2)
    with open(os.path.join(cfg_dir, "sem-path.json"),
              encoding="utf-8") as fh:
        cfg3 = json.load(fh)

    return {
        "cfg1": cfg1,
        "cfg2": cfg2,
        "cfg3": cfg3,
        "b2": b2,
        "derivadas": [c for c in cfg1["claims"]
                      if c["id"].startswith("focinho-3d-")],
        "ids": [c["id"] for c in cfg2["claims"]],
    }


def test_config_preserva_existente(tmp_path, monkeypatch) -> None:
    s = _setup_config_merge(tmp_path, monkeypatch)
    cfg1 = s["cfg1"]
    assert cfg1["path"] == "/tmp/nao-mexer"
    assert cfg1["threshold"] == 90
    assert any(c["id"] == "meu-claim-antigo" for c in cfg1["claims"])
    assert len(s["derivadas"]) == 2
    assert all("cmd" in c for c in s["derivadas"] if c["tipo"] == "command")


def test_config_idempotente(tmp_path, monkeypatch) -> None:
    s = _setup_config_merge(tmp_path, monkeypatch)
    assert len(s["ids"]) == len(set(s["ids"]))
    assert len(s["ids"]) == 3


def test_config_sem_path_recebe_alvo(tmp_path, monkeypatch) -> None:
    s = _setup_config_merge(tmp_path, monkeypatch)
    assert s["cfg3"].get("path") == s["b2"]["alvo"]["path"], s["cfg3"].get("path")


def test_config_recebe_project(tmp_path, monkeypatch) -> None:
    s = _setup_config_merge(tmp_path, monkeypatch)
    assert s["cfg3"].get("project") == "sem-path", s["cfg3"].get("project")


# ---------- 7. host gate: tiers ----------
def test_host_gate_tiers() -> None:
    r_cheio = host_gate.classificar(10.0, 10000)
    r_econ = host_gate.classificar(80.0, 3000)
    r_aperto = host_gate.classificar(60.0, 2200)
    r_crit_load = host_gate.classificar(200.0, 1000)
    r_crit_ram = host_gate.classificar(10.0, 1000)
    assert r_cheio["tier"] == "cheio" and r_cheio["paralelismo"] == 2
    assert r_econ["tier"] == "economico" and r_econ["paralelismo"] == 1
    assert r_aperto["tier"] == "aperto" and r_aperto["paralelismo"] == 1
    assert r_aperto.get("excecao") is True
    assert r_crit_load["tier"] == "critico" and r_crit_load["paralelismo"] == 0
    assert r_crit_ram["tier"] == "critico", str(r_aperto)


# ---------- 8-9. intake E2E: fluxo completo ----------
def test_intake_fluxo_completo(intake_patch, monkeypatch) -> None:
    rc, chamado = _rodar_intake_com_stub(monkeypatch)
    assert rc == 0, f"rc={rc} chamado={chamado}"
    assert "args" in chamado and "focinho-3d" in chamado["args"]


def test_intake_approvals_held(intake_patch, monkeypatch) -> None:
    _rodar_intake_com_stub(monkeypatch)
    with open(intake.APPROVALS, encoding="utf-8") as fh:
        held = [json.loads(l) for l in fh.read().splitlines()]
    assert any(h["id"] == "arte-a" or h["id"] == "arte-ab" for h in held)


# ---------- 10. intake E2E: host critico ----------
def test_intake_aborta_host_critico(intake_patch, monkeypatch) -> None:
    monkeypatch.setattr(
        intake.host_gate, "pode_lancar",
        lambda: (False, {"tier": "critico", "paralelismo": 0,
                         "motivo": "teste: host critico"}))
    rc = intake.main(["intake.py", BRIEF_PILOTO])
    with open(intake.PENDENCIAS, encoding="utf-8") as fh:
        pend = [json.loads(l) for l in fh.read().splitlines()]
    assert rc == 3, f"rc={rc}"
    assert pend and pend[-1]["estado"] == "aguardando-janela"


# ---------- 11. approvals: store canonico ----------
def test_approvals_canonico(intake_patch) -> None:
    intake.registrar_approvals(carregar_piloto())
    with open(intake.APPROVALS_CANONICO, encoding="utf-8") as fh:
        regs = [json.loads(l) for l in fh.read().splitlines()]
    assert len(regs) == 1 and regs[0]["project"] == "focinho-3d"
    assert regs[0]["human_decision"] is None
    assert regs[0]["fingerprint"] and regs[0]["modo"] == "observe"
    # idempotente: 2a chamada nao duplica no canonico
    intake.registrar_approvals(carregar_piloto())
    with open(intake.APPROVALS_CANONICO, encoding="utf-8") as fh:
        regs2 = [json.loads(l) for l in fh.read().splitlines()]
    assert len(regs2) == 1, f"regs={len(regs)} regs2={len(regs2)}"


# ---------- 12. tier aperto: log de excecao obrigatorio ----------
def test_tier_aperto_registra_excecao(intake_patch, monkeypatch) -> None:
    """Tier aperto lança, MAS o log de exceção é obrigatório (card #3556)."""
    monkeypatch.setattr(
        intake.host_gate, "pode_lancar",
        lambda: (True, {"tier": "aperto", "paralelismo": 1, "excecao": True,
                        "load1": 57.0, "avail_mb": 2200,
                        "motivo": "teste aperto"}))
    rc, chamado = _rodar_intake_com_stub(monkeypatch)
    excs = []
    if os.path.exists(intake.EXCECOES):
        with open(intake.EXCECOES, encoding="utf-8") as fh:
            excs = [json.loads(l) for l in fh.read().splitlines()]
    assert rc == 0 and chamado.get("args"), f"rc={rc} chamado={chamado}"
    assert len(excs) == 1 and excs[0]["slug"] == "focinho-3d", f"excs={len(excs)}"
    assert "#3556" in excs[0]["autorizacao"]


# ---------- 13. integracao real com o orquestrador do Roger ----------
def test_integracao_build_worker_prompt(intake_patch) -> None:
    """Integracao REAL: o config gerado sobrevive ao build_worker_prompt do Roger.

    Foi assim que a campanha piloto morreu (KeyError 'project'). Este teste
    importa o orquestrador de verdade e passa o config gerado — qualquer campo
    exigido que faltar estoura aqui, nao na rodada 1 da campanha.
    """
    import importlib.util
    SCRIPTS = "/home/samuel/.hermes/scripts"
    if SCRIPTS not in sys.path:
        sys.path.insert(0, SCRIPTS)  # orquestrador importa loop_handoff (irmao)
    spec = importlib.util.spec_from_file_location(
        "orq", os.path.join(SCRIPTS, "loop_orchestrator_unified.py"))
    orq = importlib.util.module_from_spec(spec)
    try:
        assert spec.loader is not None
        spec.loader.exec_module(orq)
    except Exception as e:
        pytest.fail(f"import falhou: {type(e).__name__}: {e}")

    config_gerar.gravar(carregar_piloto())
    with open(os.path.join(intake.config_gerar.CONFIG_DIR, "focinho-3d.json"),
              encoding="utf-8") as fh:
        cfg = json.load(fh)
    try:
        p = orq.build_worker_prompt(cfg, "gap de teste", "test", 1)
    except KeyError as e:
        pytest.fail(f"KeyError {e} — campo exigido faltando no config")
    assert isinstance(p, str) and "focinho-3d" in p, str(p)[:80]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
