"""Testes do produtor de brief (I3) — entrevista objetivo cru -> brief válido."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import brief_entrevista as be  # noqa: E402
from brief_validar import validar  # noqa: E402

RESPOSTAS_OK = {
    "problema": "tarefas espalhadas sem visao de status",
    "resultado": "ver parado/andando/pronto em uma tela",
    "pessoas": "eu e a equipe",
    "prazo": "sem prazo obrigatorio",
    "suposicoes": ["sem internet primeiro"],
    "objetivos": [
        {"texto": "ver status em 3 colunas", "prioridade": "alta"},
        {"texto": "tema escuro", "prioridade": "baixa"},
    ],
    "criteria_replace": [
        {"id": "teste-verde", "tipo": "claim", "passo": "suite passa",
         "claim": {"tipo": "command", "comando": "true"}},
        {"id": "visual-ok", "tipo": "humano", "passo": "tela legivel?",
         "evidencia": "/repo/_shots/tela.png", "veredito": "pendente"},
    ],
}


def test_esqueleto_tem_perguntas_e_alvo():
    b = be.esqueleto("Fechar o gap de contraste do site X para 4.5:1",
                     "site-x", "/home/x/site", "roger")
    assert b["versao"] == 1
    assert b["alvo"]["projeto_config"] == "site-x"
    assert len(be.perguntas()) == 5
    assert b["criterios_aceito"][0]["tipo"] == "humano"  # placeholder honesto


def test_preencher_completo_valida():
    b = be.preencher(
        be.esqueleto("Fechar o gap de contraste do site X para 4.5:1",
                     "site-x", "/home/x/site", "roger"),
        RESPOSTAS_OK)
    erros, info = validar(b)
    assert not erros, erros
    assert info["n_claim"] == 1 and info["n_humano"] == 1
    assert b["objetivos"][0]["prioridade"] == "alta"


def test_preencher_vazio_e_invalido():
    b = be.preencher(
        be.esqueleto("Fechar o gap de contraste do site X para 4.5:1",
                     "site-x", "/home/x/site", "roger"),
        {})
    erros, _ = validar(b)
    assert any("evidencia" in e for e in erros)


def test_cli_novo_imprime_perguntas():
    r = subprocess.run(
        [sys.executable, os.path.join(AQUI, "brief_entrevista.py"),
         "--novo", "Corrigir o contraste do header para 4.5:1",
         "--slug", "site-x", "--path", "/home/x/site"],
        capture_output=True, text=True, timeout=60)
    assert r.returncode == 0
    d = json.loads(r.stdout)
    assert d["brief"]["objetivo"].startswith("Corrigir")
    assert any(p["campo"] == "problema" for p in d["perguntas"])


def test_preencher_aceita_wrapper_do_novo():
    """--novo devolve {"brief":..., "perguntas":...}; --preencher deve aceitar esse wrapper."""
    import subprocess as sp
    with tempfile.TemporaryDirectory() as tmp:
        r = sp.run([sys.executable, os.path.join(AQUI, "brief_entrevista.py"),
                    "--novo", "objetivo de teste", "--slug", "s", "--path", "/tmp"],
                   capture_output=True, text=True, timeout=60)
        wrapper = os.path.join(tmp, "w.json")
        with open(wrapper, "w", encoding="utf-8") as fh:
            fh.write(r.stdout)
        resp = os.path.join(tmp, "r.json")
        with open(resp, "w", encoding="utf-8") as fh:
            json.dump(RESPOSTAS_OK, fh)
        r2 = sp.run([sys.executable, os.path.join(AQUI, "brief_entrevista.py"),
                     "--preencher", wrapper, "--respostas", resp],
                    capture_output=True, text=True, timeout=60)
        assert r2.returncode == 0, r2.stdout + r2.stderr
        assert "BRIEF VÁLIDO" in r2.stdout


def test_cli_preencher_grava_brief():
    with tempfile.TemporaryDirectory() as tmp:
        esq = be.esqueleto("Corrigir o contraste do header para 4.5:1",
                           "site-x", "/home/x/site", "roger")
        p_esq = os.path.join(tmp, "esq.json")
        p_resp = os.path.join(tmp, "resp.json")
        with open(p_esq, "w", encoding="utf-8") as fh:
            json.dump(esq, fh)
        with open(p_resp, "w", encoding="utf-8") as fh:
            json.dump(RESPOSTAS_OK, fh)
        r = subprocess.run(
            [sys.executable, os.path.join(AQUI, "brief_entrevista.py"),
             "--preencher", p_esq, "--respostas", p_resp],
            capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "BRIEF VÁLIDO" in r.stdout
        saida = os.path.join(tmp, "esq-completo.json")
        assert os.path.exists(saida)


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