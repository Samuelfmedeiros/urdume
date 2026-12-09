#!/usr/bin/env python3
"""Suíte de testes do corredor urdume -> Roger (sem framework, sem navegador).

Roda: python3 test_corredor.py   (rc 0 = tudo verde)

Casos:
  1. validador aceita o brief piloto (2 claim + 2 humano)
  2. validador reprova brief quebrado (fail-closed): objetivo curto, criterio
     claim sem claim.tipo, criterio humano sem evidencia, prioridade sem desafio
  3. config_gerar preserva config existente (merge aditivo) e nao duplica claims
  4. host_gate classifica os 3 tiers (cheio/economico/critico)
  5. intake end-to-end: host forçado 'economico', launcher stubado -> fluxo
     completo (config + approvals held + launch chamado)
  6. intake end-to-end: host forçado 'critico' -> aborta rc 3 e registra pendencia
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import config_gerar  # noqa: E402
import host_gate  # noqa: E402
import intake  # noqa: E402
from brief_validar import validar  # noqa: E402

BRIEF_PILOTO = os.path.join(AQUI, "briefs", "focinho-3d-20261207.json")
RESULTADOS: list[tuple[bool, str]] = []


def caso(nome: str, passou: bool, extra: str = "") -> None:
    RESULTADOS.append((passou, nome))
    print(f"{'PASSOU' if passou else 'FALHOU'} {nome}"
          + (f" — {extra}" if extra and not passou else ""))


def carregar_piloto() -> dict:
    with open(BRIEF_PILOTO, encoding="utf-8") as fh:
        return json.load(fh)


# ---------- 1. validador: piloto ----------
def t1_validador_piloto() -> None:
    erros, info = validar(carregar_piloto())
    caso("1 validador aceita o brief piloto", not erros and
         info["n_claim"] == 2 and info["n_humano"] == 2, str(erros))


# ---------- 2. validador: fail-closed ----------
def t2_validador_reprova() -> None:
    b = carregar_piloto()
    b["objetivo"] = "curto"
    b["criterios_aceito"].append({"id": "x1", "tipo": "claim", "passo": "sem claim",
                                  "claim": {}})
    b["criterios_aceito"].append({"id": "x2", "tipo": "humano", "passo": "sem evidencia"})
    b["objetivos"][0]["desafio"] = {"questionado": True}
    erros, _ = validar(b)
    textos = " | ".join(erros)
    caso("2 validador reprova brief quebrado (fail-closed)",
         any("objetivo" in e for e in erros)
         and any("evidencia" in e for e in erros)
         and any("desafio" in e for e in erros), textos)


# ---------- 3. config: aditivo + idempotente ----------
def t3_config_merge() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        cfg_dir = os.path.join(tmp, "test-loop")
        os.makedirs(cfg_dir)
        antigo_dir = config_gerar.CONFIG_DIR
        config_gerar.CONFIG_DIR = cfg_dir
        try:
            # config existente com campo alheio
            existente = {"path": "/tmp/nao-mexer", "claims": [
                {"id": "meu-claim-antigo", "tipo": "exists", "alvo": "/tmp/x"}],
                "threshold": 90}
            with open(os.path.join(cfg_dir, "focinho-3d.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(existente, fh)

            r1 = config_gerar.gravar(carregar_piloto())
            cfg1 = json.load(open(r1["path"], encoding="utf-8"))
            preservou_path = cfg1["path"] == "/tmp/nao-mexer"
            preservou_threshold = cfg1["threshold"] == 90
            manteve_antiga = any(c["id"] == "meu-claim-antigo" for c in cfg1["claims"])
            derivadas = [c for c in cfg1["claims"] if c["id"].startswith("focinho-3d-")]
            cmd_ok = all("cmd" in c for c in derivadas if c["tipo"] == "command")

            r2 = config_gerar.gravar(carregar_piloto())  # 2a rodada
            cfg2 = json.load(open(r2["path"], encoding="utf-8"))
            ids = [c["id"] for c in cfg2["claims"]]
            sem_duplicata = len(ids) == len(set(ids))

            caso("3 config aditivo (preserva existente, deriva claims, campo cmd)",
                 preservou_path and preservou_threshold and manteve_antiga
                 and len(derivadas) == 2 and cmd_ok)
            caso("3b config idempotente (2a rodada nao duplica)",
                 sem_duplicata and len(ids) == 3)

            # regressao do launch: config sem 'path' (launcher exige) ->
            # gerador preenche a partir do alvo do brief
            with open(os.path.join(cfg_dir, "sem-path.json"), "w",
                      encoding="utf-8") as fh:
                json.dump({"claims": []}, fh)
            b2 = carregar_piloto()
            b2["alvo"] = dict(b2["alvo"], projeto_config="sem-path")
            config_gerar.gravar(b2)
            cfg3 = json.load(open(os.path.join(cfg_dir, "sem-path.json"),
                                  encoding="utf-8"))
            caso("3c config sem path recebe alvo.path (regressao do launcher)",
                 cfg3.get("path") == b2["alvo"]["path"], str(cfg3.get("path")))
            caso("3d config recebe project (worker do Roger exige)",
                 cfg3.get("project") == "sem-path", str(cfg3.get("project")))
        finally:
            config_gerar.CONFIG_DIR = antigo_dir


# ---------- 4. host gate: 3 tiers ----------
def t4_host_gate() -> None:
    r_cheio = host_gate.classificar(10.0, 10000)
    r_econ = host_gate.classificar(80.0, 3000)
    r_aperto = host_gate.classificar(60.0, 2200)
    r_crit_load = host_gate.classificar(200.0, 1000)
    r_crit_ram = host_gate.classificar(10.0, 1000)
    caso("4 host_gate: cheio(par 2)/economico(par 1)/aperto(par 1+excecao)/critico(aborta)",
         r_cheio["tier"] == "cheio" and r_cheio["paralelismo"] == 2
         and r_econ["tier"] == "economico" and r_econ["paralelismo"] == 1
         and r_aperto["tier"] == "aperto" and r_aperto["paralelismo"] == 1
         and r_aperto.get("excecao") is True
         and r_crit_load["tier"] == "critico" and r_crit_load["paralelismo"] == 0
         and r_crit_ram["tier"] == "critico", str(r_aperto))


def t8_aperto_registra_excecao() -> None:
    """Tier aperto lança, MAS o log de exceção é obrigatório (card #3556)."""
    with tempfile.TemporaryDirectory() as tmp:
        _patch_intake(tmp)
        orig_run = subprocess.run
        chamado = {}

        def stub_run(args, **kw):
            chamado["args"] = args
            return subprocess.CompletedProcess(args, 0, "campanha lancada", "")

        subprocess.run = stub_run
        old_launcher = intake.LAUNCHER
        intake.LAUNCHER = "/bin/true"
        try:
            # força tier aperto
            orig_gate = intake.host_gate.pode_lancar
            intake.host_gate.pode_lancar = lambda: (
                True, {"tier": "aperto", "paralelismo": 1, "excecao": True,
                       "load1": 57.0, "avail_mb": 2200,
                       "motivo": "teste aperto"})
            rc = intake.main(["intake.py", BRIEF_PILOTO])
            excs = []
            if os.path.exists(intake.EXCECOES):
                excs = [json.loads(l) for l in
                        open(intake.EXCECOES, encoding="utf-8")
                        .read().splitlines()]
            caso("8 tier aperto registra exceção antes do launch",
                 rc == 0 and chamado.get("args") and len(excs) == 1
                 and excs[0]["slug"] == "focinho-3d"
                 and "#3556" in excs[0]["autorizacao"],
                 f"rc={rc} excs={len(excs)}")
        finally:
            subprocess.run = orig_run
            intake.LAUNCHER = old_launcher
            intake.host_gate.pode_lancar = orig_gate
            _unpatch_intake()


# ---------- 5. intake E2E: fluxo completo ----------
def t5_intake_completo() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        _patch_intake(tmp)
        orig_run = subprocess.run
        chamado = {}

        def stub_run(args, **kw):
            chamado["args"] = args
            return subprocess.CompletedProcess(args, 0, "campanha lancada", "")

        subprocess.run = stub_run
        old_launcher = intake.LAUNCHER
        intake.LAUNCHER = "/bin/true"
        try:
            rc = intake.main([ "intake.py", BRIEF_PILOTO ])
            caso("5 intake fluxo completo lanca campanha (tier economico)",
                 rc == 0 and "args" in chamado
                 and "focinho-3d" in chamado["args"],
                 f"rc={rc} chamado={chamado}")
            held = [json.loads(l) for l in
                    open(intake.APPROVALS, encoding="utf-8").read().splitlines()]
            caso("5b approvals held registrados antes do launch",
                 any(h["id"] == "arte-a" or h["id"] == "arte-ab" for h in held))
        finally:
            subprocess.run = orig_run
            intake.LAUNCHER = old_launcher
            _unpatch_intake()


# ---------- 6. intake E2E: host critico ----------
def t6_intake_aborta() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        _patch_intake(tmp)
        try:
            # força tier critico
            orig = intake.host_gate.pode_lancar
            intake.host_gate.pode_lancar = lambda: (
                False, {"tier": "critico", "paralelismo": 0,
                        "motivo": "teste: host critico"})
            rc = intake.main(["intake.py", BRIEF_PILOTO])
            pend = [json.loads(l) for l in
                    open(intake.PENDENCIAS, encoding="utf-8").read().splitlines()]
            caso("6 intake aborta em host critico e registra pendencia",
                 rc == 3 and pend and pend[-1]["estado"] == "aguardando-janela",
                 f"rc={rc}")
        finally:
            intake.host_gate.pode_lancar = orig
            _unpatch_intake()


def _patch_intake(tmp: str) -> None:
    intake.host_gate.pode_lancar = lambda: (
        True, {"tier": "economico", "paralelismo": 1, "motivo": "teste"})
    intake.config_gerar.CONFIG_DIR = os.path.join(tmp, "test-loop")
    os.makedirs(intake.config_gerar.CONFIG_DIR, exist_ok=True)
    intake.PENDENCIAS = os.path.join(tmp, "pend.jsonl")
    intake.APPROVALS = os.path.join(tmp, "appr.jsonl")
    intake.APPROVALS_CANONICO = os.path.join(tmp, "approvals-observe.jsonl")
    intake.EXCECOES = os.path.join(tmp, "excecoes.jsonl")
    os.environ["ROGER_INTAKE_AUTOLAUNCH"] = "1"


def _unpatch_intake() -> None:
    intake.host_gate.pode_lancar = host_gate.pode_lancar
    intake.config_gerar.CONFIG_DIR = config_gerar.CONFIG_DIR


def t7_approvals_canonico() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        _patch_intake(tmp)
        try:
            intake.registrar_approvals(carregar_piloto())
            regs = [json.loads(l) for l in
                    open(intake.APPROVALS_CANONICO, encoding="utf-8")
                    .read().splitlines()]
            formato_ok = (len(regs) == 1 and regs[0]["project"] == "focinho-3d"
                          and regs[0]["human_decision"] is None
                          and regs[0]["fingerprint"]
                          and regs[0]["modo"] == "observe")
            # idempotente: 2a chamada nao duplica no canonico
            intake.registrar_approvals(carregar_piloto())
            regs2 = [json.loads(l) for l in
                     open(intake.APPROVALS_CANONICO, encoding="utf-8")
                     .read().splitlines()]
            caso("7 approvals no store canonico (formato + fingerprint + "
                 "idempotente)", formato_ok and len(regs2) == 1,
                 f"regs={len(regs)} regs2={len(regs2)}")
        finally:
            _unpatch_intake()


def t9_integracao_worker_roger() -> None:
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
        spec.loader.exec_module(orq)
    except Exception as e:
        caso("9 integracao worker do Roger (import)", False,
             f"import falhou: {type(e).__name__}: {e}")
        return
    with tempfile.TemporaryDirectory() as tmp:
        _patch_intake(tmp)
        try:
            config_gerar.gravar(carregar_piloto())
            cfg = json.load(open(os.path.join(
                intake.config_gerar.CONFIG_DIR, "focinho-3d.json"),
                encoding="utf-8"))
            try:
                p = orq.build_worker_prompt(cfg, "gap de teste", "test", 1)
                ok = isinstance(p, str) and "focinho-3d" in p
                caso("9 integracao: build_worker_prompt roda com config gerado",
                     ok, str(p)[:80])
            except KeyError as e:
                caso("9 integracao: build_worker_prompt roda com config gerado",
                     False, f"KeyError {e} — campo exigido faltando no config")
            except Exception as e:
                caso("9 integracao: build_worker_prompt roda com config gerado",
                     False, f"{type(e).__name__}: {e}")
        finally:
            _unpatch_intake()


def main() -> int:
    t1_validador_piloto()
    t2_validador_reprova()
    t3_config_merge()
    t4_host_gate()
    t5_intake_completo()
    t6_intake_aborta()
    t7_approvals_canonico()
    t8_aperto_registra_excecao()
    t9_integracao_worker_roger()
    passou = sum(1 for ok, _ in RESULTADOS if ok)
    print(f"\nTOTAL: {passou}/{len(RESULTADOS)} casos")
    return 0 if passou == len(RESULTADOS) else 1


if __name__ == "__main__":
    raise SystemExit(main())