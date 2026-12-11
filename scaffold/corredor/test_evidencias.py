"""Testes da coleta de evidência dos claims (fecha o loop brief -> gate do I2)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import evidencias  # noqa: E402
from brief_validar import validar  # noqa: E402


def _brief(claims):
    return {
        "versao": 1,
        "objetivo": "Teste de coleta de evidencia",
        "criterios_aceito": claims,
        "alvo": {"projeto_config": "teste-ev", "path": "/tmp",
                 "dominio": "roger"},
    }


def test_coletar_exists_pass_e_fail():
    b = _brief([
        {"id": "tmp", "tipo": "claim", "passo": "/tmp existe",
         "claim": {"tipo": "exists", "alvo": "/tmp"}},
        {"id": "ausente", "tipo": "claim", "passo": "arquivo inexistente",
         "claim": {"tipo": "exists", "alvo": "/nao/existe/xyz-abc"}},
    ])
    erros, _ = validar(b)
    assert not erros, erros
    ev = evidencias.coletar(b)
    assert ev["tmp"] == "PASS"
    assert ev["ausente"] == "FAIL"


def test_coletar_sem_claims_retorna_vazio():
    b = _brief([{"id": "h1", "tipo": "humano", "passo": "veredito do dono",
                "evidencia": "/tmp/print-tela.png", "veredito": "pendente"}])
    erros, info = validar(b)
    assert not erros, erros
    assert info["n_humano"] == 1
    assert evidencias.coletar(b) == {}  # humano nunca e coletado aqui


def test_cli_imprime_resumo_e_grava_out():
    b = _brief([
        {"id": "tmp", "tipo": "claim", "passo": "/tmp existe",
         "claim": {"tipo": "exists", "alvo": "/tmp"}},
    ])
    with tempfile.TemporaryDirectory() as tmp:
        pb = os.path.join(tmp, "b.json")
        out = os.path.join(tmp, "ev.json")
        with open(pb, "w", encoding="utf-8") as fh:
            json.dump(b, fh)
        r = subprocess.run([sys.executable, os.path.join(AQUI, "evidencias.py"),
                            pb, "--out", out],
                           capture_output=True, text=True, timeout=300)
        assert r.returncode == 0, r.stdout + r.stderr
        assert '"tmp": "PASS"' in r.stdout
        with open(out, encoding="utf-8") as fh:
            gravado = json.load(fh)
        assert gravado["tmp"] == "PASS"


def test_cli_brief_invalido_rc2():
    b = _brief([])  # sem criterios -> invalido
    with tempfile.TemporaryDirectory() as tmp:
        pb = os.path.join(tmp, "b.json")
        with open(pb, "w", encoding="utf-8") as fh:
            json.dump(b, fh)
        r = subprocess.run([sys.executable, os.path.join(AQUI, "evidencias.py"),
                            pb], capture_output=True, text=True, timeout=60)
        assert r.returncode == 2
        assert "INVÁLIDO" in r.stdout


if __name__ == "__main__":
    testes = [(n, f) for n, f in sorted(globals().items())
              if n.startswith("test_") and callable(f)]
    falhas = 0
    for nome, fn in testes:
        try:
            fn()
            print(f"PASSOU {nome}")
        except AssertionError as e:
            falhas += 1
            print(f"FALHOU {nome}: {e}")
        except Exception as e:
            falhas += 1
            print(f"ERRO {nome}: {type(e).__name__}: {e}")
    print(f"\nTOTAL: {len(testes) - falhas}/{len(testes)}")
    raise SystemExit(1 if falhas else 0)