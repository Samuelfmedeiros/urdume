#!/usr/bin/env python3
"""Entrevista de brief (I3) — objetivo cru -> brief-esqueleto -> brief completo.

Dois modos:
  --novo      dado um objetivo cru, monta o ESQUELETO válido do brief e
              imprime as perguntas da fase 1 para o humano responder.
  --preencher aplica as respostas (JSON) ao esqueleto, VALIDA e (opcional)
              roda o intake (--launch). Aceita o wrapper do --novo ({"brief": ...})
              ou o brief cru.

Por que existe: a camada de início precisa de porta de entrada para OUTRA
pessoa. Ela manda o objetivo em texto; o sistema faz as perguntas certas,
monta o brief no contrato e entrega ao corredor (urdume-roger-intake).

Uso:
  brief_entrevista.py --novo "objetivo" --slug x --path /caminho --dominio d
  brief_entrevista.py --preencher <esq-ou-wrapper.json> --respostas <resp.json> [--launch]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from brief_validar import validar  # noqa: E402

PERGUNTAS_FASE1 = [
    ("problema", "Que problema existe hoje? O que dói?"),
    ("resultado", "O que muda quando o problema estiver resolvido?"),
    ("pessoas", "Quem é afetado? quem usa? quem decide?"),
    ("prazo", "Existe prazo? (se não: 'sem prazo obrigatório')"),
    ("suposicoes", "O que você está supondo? de quo depende o projeto?"),
]


def esqueleto(objetivo: str, slug: str, path: str, dominio: str,
              destino: str | None = None) -> dict:
    """Brief mínimo VÁLIDO: o validador exige pelo menos 1 critério."""
    return {
        "versao": 1,
        "objetivo": objetivo.strip()[:400],
        "problema": "",
        "pessoas": "",
        "prazo": "sem prazo obrigatório",
        "suposicoes": [],
        "objetivos": [],
        "regras": {"sempre": [], "nunca": [], "extremos": []},
        "escopo": {"dentro": [], "fora": []},
        "stack": "",
        "deploy": "",
        # placeholder honesto: 1 critério humano SEM evidência ainda — obriga
        # o humano a apontar a evidência antes de valarar (fail-closed).
        "criterios_aceito": [
            {"id": "veredito-humano", "tipo": "humano",
             "passo": "(definir na entrevista)",
             "evidencia": "", "veredito": "pendente"}
        ],
        "human_decisions": [],
        "alvo": {"projeto_config": slug, "path": path, "dominio": dominio},
        "_destino": destino or "",
    }


def perguntas() -> list[dict]:
    return [{"campo": c, "pergunta": p} for c, p in PERGUNTAS_FASE1]


def preencher(esq: dict, respostas: dict) -> dict:
    """Aplica respostas da fase 1 ao esqueleto (mescla, não substitui)."""
    b = dict(esq)
    for campo in ("problema", "resultado", "pessoas", "prazo"):
        if respostas.get(campo):
            b[campo] = str(respostas[campo]).strip()
    if respostas.get("suposicoes"):
        sup = respostas["suposicoes"]
        b["suposicoes"] = sup if isinstance(sup, list) else [str(sup)]
    objetivos = respostas.get("objetivos")
    if objetivos:
        norm = []
        for o in (objetivos if isinstance(objetivos, list) else [objetivos]):
            if isinstance(o, str):
                norm.append({"texto": o, "prioridade": "media"})
            elif isinstance(o, dict) and o.get("texto"):
                norm.append({"texto": o["texto"],
                             "prioridade": o.get("prioridade", "media")})
        b["objetivos"] = norm
    if respostas.get("regras"):
        b["regras"] = {**b.get("regras", {}), **respostas["regras"]}
    if respostas.get("criteria_replace"):
        b["criterios_aceito"] = respostas["criteria_replace"]
    return b


def main(argv: list[str]) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--novo", metavar="OBJETIVO")
    ap.add_argument("--slug", default="")
    ap.add_argument("--path", default="")
    ap.add_argument("--dominio", default="roger")
    ap.add_argument("--destino", default="")
    ap.add_argument("--preencher", metavar="ESQUELETO.json")
    ap.add_argument("--respostas", metavar="RESPOSTAS.json")
    ap.add_argument("--saida", metavar="BRIEF.json")
    ap.add_argument("--launch", action="store_true")
    a = ap.parse_args(argv)

    if a.novo:
        b = esqueleto(a.novo, a.slug or "projeto", a.path or "/tmp",
                      a.dominio, a.destino)
        erros, _ = validar(b)
        if erros:
            # o esqueleto pode falhar só por evidencia vazia — avisar, não travar
            # (aviso no stderr: o stdout segue sendo JSON puro para o chamador)
            print("AVISO: esqueleto incompleto (esperado):", file=sys.stderr)
            for e in erros:
                print(f"  - {e}", file=sys.stderr)
        print(json.dumps({"brief": b, "perguntas": perguntas()},
                         ensure_ascii=False, indent=1))
        return 0

    if a.preencher and a.respostas:
        with open(a.preencher, encoding="utf-8") as fh:
            esq = json.load(fh)
        # aceita o wrapper do --novo ({"brief": ..., "perguntas": ...}) ou o brief cru
        if isinstance(esq, dict) and isinstance(esq.get("brief"), dict):
            esq = esq["brief"]
        with open(a.respostas, encoding="utf-8") as fh:
            resp = json.load(fh)
        b = preencher(esq, resp)
        erros, info = validar(b)
        if erros:
            print("BRIEF INVÁLIDO — perguntas que ficaram sem resposta:")
            for e in erros:
                print(f"  - {e}")
            return 2
        print(f"BRIEF VÁLIDO: {info['n_claim']} claim / {info['n_humano']} humano")
        saida = a.saida or a.preencher.replace(".json", "-completo.json")
        with open(saida, "w", encoding="utf-8") as fh:
            json.dump(b, fh, ensure_ascii=False, indent=1)
        print(f"brief gravado: {saida}")
        if a.launch:
            r = subprocess.run([sys.executable, os.path.join(AQUI, "intake.py"),
                                saida], capture_output=True, text=True, timeout=240)
            print((r.stdout or "")[-1200:])
            return r.returncode
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))