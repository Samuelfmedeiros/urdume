---
name: urdume-fase1-porque
description: Use na FASE 1 do planejador urdume (Por quê) — entrevista guiada que define problema, objetivos priorizados, pessoas envolvidas, prazo e suposições, e gera o prompt pronto pro harness. Especificar aqui economiza token depois.
---

# URDUME Fase 1 — POR QUÊ (entrevista → prompt)

Entrevista curta (teto 30 min). Cada resposta é uma decisão que você tira da IA
— token que ela gastaria adivinhando você gasta agora, acertando.

## Perguntas (responder todas, mesmo que breve)

1. **Problema** — que problema existe hoje? O que dói?
2. **Mudança** — o que muda quando o problema estiver resolvido? (resultado observável)
3. **Objetivos** — liste e marque prioridade **alta / média / baixa** (a implementação segue essa ordem)
4. **Pessoas** — quem é afetado? quem usa? quem decide?
5. **Prazo** — existe? Se não, escreva "sem prazo obrigatório".
6. **Suposições** — o que você está supondo? de quo o projeto depende?

## Saída — prompt pronto (copiar e colar no harness)

Ao terminar, monte EXATAMENTE este bloco e entregue:

```
CONTEXTO DO PROJETO (fase 1 — por quê)

Problema: <resposta 1>
Resultado esperado: <resposta 2>
Objetivos priorizados:
  [alta] <...>
  [media] <...>
  [baixa] <...>
Pessoas envolvidas: <resposta 4>
Prazo: <resposta 5>
Suposições e dependências: <resposta 6>

TAREFA: com esse contexto, liste as perguntas que você ainda precisa responder
para construir a solução. NÃO escreva código ainda. NÃO decida stack ainda.
```

## Regras

- Não deixar campo em branco: "não sei" é resposta válida, registrada como suposição.
- O prompt gerado vai para `docs/specs/fase1-porque.md` (versionado).